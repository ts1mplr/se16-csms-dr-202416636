"""Tác vụ nền thời gian thực (ticker) — thay cho Spring ``@Scheduled``.

Chạy trong ``lifespan`` của FastAPI bằng ``asyncio.create_task``; mỗi chu kỳ mở
một ``AsyncSession`` riêng và bọc toàn bộ trong ``transaction(db)``.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.config import settings
from ..db import AsyncSessionLocal, queries, transaction
from ..models import Charger
from .charger_service import reconcile_charger
from .refund import NO_SHOW_FORFEIT
from .session_service import settle_session

logger = logging.getLogger(__name__)

MAX_SESSION_DURATION = timedelta(hours=2)


def _locked_charger(charger_id: int):
    """Câu lệnh khoá trụ theo thứ tự charger -> session (tránh deadlock)."""
    return select(Charger).where(Charger.id == charger_id).with_for_update()


async def auto_stop_for_next_reservation(db: AsyncSession, now: datetime) -> int:
    """UC-07: ngắt phiên khi chạm mốc start_time của lượt đặt kế tiếp của người khác."""
    sessions = await queries.sessions.list_charging(db)

    stopped = 0
    for candidate in sessions:
        charger = await db.scalar(_locked_charger(candidate.charger_id))
        if charger is None:
            continue

        session = await queries.sessions.get_session(db, candidate.id, for_update=True)
        if session is None or session.status != "charging":
            continue

        own_reservation = await find_own_reservation(db, session)
        next_reservation = await queries.reservations.get_next_blocking_for_session(
            db,
            session.charger_id,
            session.start_time,
            session.user_id,
            now,
            exclude_reservation_id=(
                own_reservation.id if own_reservation is not None else None
            ),
        )
        if next_reservation is None:
            continue

        ended_at = max(next_reservation.start_time, session.start_time)
        await settle_session(db, charger, session, ended_at)
        stopped += 1

    return stopped


async def forfeit_no_show(db: AsyncSession, now: datetime) -> int:
    """EB-03: quá end_time mà chủ lịch không tới sạc -> mất 100% cọc."""
    reservations = await queries.reservations.list_expired_booked(
        db, now, for_update=True
    )

    forfeited = 0
    for reservation in reservations:
        attended = await queries.sessions.has_attended_reservation(
            db,
            reservation.charger_id,
            reservation.user_id,
            reservation.start_time,
            reservation.end_time,
        )
        if attended:
            continue

        reservation.refund_amount = NO_SHOW_FORFEIT.refund(
            reservation.deposit_amount, 0
        )
        reservation.status = "closed"

        charger = await db.scalar(_locked_charger(reservation.charger_id))
        if charger is not None:
            await reconcile_charger(db, charger)
        forfeited += 1

    return forfeited


async def reconcile_all(db: AsyncSession) -> None:
    chargers = await queries.chargers.list_chargers(db)
    for charger in chargers:
        await reconcile_charger(db, charger)


async def auto_stop_expired_sessions(db: AsyncSession, now: datetime) -> int:
    """Ngắt mọi phiên sạc đã vượt quá thời lượng tối đa 2 giờ."""
    sessions = await queries.sessions.list_expired_charging(
        db, now - MAX_SESSION_DURATION
    )

    stopped = 0
    for candidate in sessions:
        charger = await db.scalar(_locked_charger(candidate.charger_id))
        if charger is None:
            continue

        session = await queries.sessions.get_session(db, candidate.id, for_update=True)
        if session is None or session.status != "charging":
            continue

        ended_at = session.start_time + MAX_SESSION_DURATION
        await settle_session(db, charger, session, ended_at)
        stopped += 1

    return stopped


async def run_cycle() -> None:
    async with AsyncSessionLocal() as db:
        try:
            now = datetime.now(timezone.utc)
            async with transaction(db):
                stopped = await auto_stop_for_next_reservation(db, now)
                stopped += await auto_stop_expired_sessions(db, now)
                forfeited = await forfeit_no_show(db, now)
                await reconcile_all(db)
            if stopped or forfeited:
                logger.info(
                    "Ticker: ngắt %s phiên, thu cọc %s lịch không đến",
                    stopped,
                    forfeited,
                )
        except Exception:
            logger.exception("Ticker gặp lỗi, đã rollback chu kỳ này")


async def ticker_loop(stop_event: asyncio.Event) -> None:
    logger.info(
        "Background ticker khởi động (chu kỳ %ss)", settings.tick_interval_seconds
    )
    while not stop_event.is_set():
        await run_cycle()
        try:
            await asyncio.wait_for(
                stop_event.wait(), timeout=settings.tick_interval_seconds
            )
        except asyncio.TimeoutError:
            continue
    logger.info("Background ticker đã dừng")


__all__ = [
    "MAX_SESSION_DURATION",
    "auto_stop_expired_sessions",
    "auto_stop_for_next_reservation",
    "forfeit_no_show",
    "reconcile_all",
    "run_cycle",
    "ticker_loop",
]
