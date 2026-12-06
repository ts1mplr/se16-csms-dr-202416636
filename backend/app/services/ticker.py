import asyncio
import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, or_, select

from ..config import settings
from ..database import AsyncSessionLocal
from ..models import Charger, ChargingSession, Reservation
from . import lookups
from .charger_service import reconcile_charger
from .session_service import settle_session

logger = logging.getLogger(__name__)


async def auto_stop_for_next_reservation(db, now: datetime) -> int:
    """UC-07: ngắt phiên khi chạm mốc start_time của lượt đặt kế tiếp của người khác."""
    sessions = (
        await db.scalars(
            select(ChargingSession).where(ChargingSession.status == "charging")
        )
    ).all()

    stopped = 0
    for candidate in sessions:
        charger = await db.get(Charger, candidate.charger_id, with_for_update=True)
        if charger is None:
            continue

        session = await db.scalar(
            select(ChargingSession)
            .where(ChargingSession.id == candidate.id)
            .with_for_update()
        )
        if session is None or session.status != "charging":
            continue

        own_reservation = await lookups.find_session_reservation(db, session)

        statement = select(Reservation).where(
            Reservation.charger_id == session.charger_id,
            Reservation.status == "booked",
            Reservation.start_time <= now,
            Reservation.start_time > session.start_time,
            Reservation.user_id.is_distinct_from(session.user_id),
        )
        if own_reservation is not None:
            statement = statement.where(Reservation.id != own_reservation.id)

        next_reservation = await db.scalar(
            statement.order_by(Reservation.start_time).limit(1)
        )
        if next_reservation is None:
            continue

        ended_at = max(next_reservation.start_time, session.start_time)
        await settle_session(db, charger, session, ended_at)
        stopped += 1

    return stopped


async def forfeit_no_show(db, now: datetime) -> int:
    """EB-03: quá end_time mà chủ lịch không tới sạc -> mất 100% cọc."""
    reservations = (
        await db.scalars(
            select(Reservation)
            .where(
                Reservation.status == "booked",
                Reservation.end_time <= now,
            )
            .with_for_update()
        )
    ).all()

    forfeited = 0
    for reservation in reservations:
        attended = await db.scalar(
            select(func.count())
            .select_from(ChargingSession)
            .where(
                ChargingSession.charger_id == reservation.charger_id,
                ChargingSession.user_id == reservation.user_id,
                ChargingSession.start_time < reservation.end_time,
                or_(
                    ChargingSession.end_time.is_(None),
                    ChargingSession.end_time > reservation.start_time,
                ),
            )
        )
        if attended:
            continue

        reservation.refund_amount = Decimal("0.00")
        reservation.status = "closed"

        charger = await db.get(Charger, reservation.charger_id, with_for_update=True)
        if charger is not None:
            await reconcile_charger(db, charger)
        forfeited += 1

    return forfeited


async def reconcile_all(db) -> None:
    chargers = (await db.scalars(select(Charger))).all()
    for charger in chargers:
        await reconcile_charger(db, charger)


async def auto_stop_expired_sessions(db, now: datetime) -> int:
    """Ngắt mọi phiên sạc đã vượt quá thời lượng tối đa 2 giờ."""
    max_duration = timedelta(hours=2)
    sessions = (
        await db.scalars(
            select(ChargingSession).where(
                ChargingSession.status == "charging",
                ChargingSession.start_time <= now - max_duration,
            )
        )
    ).all()

    stopped = 0
    for candidate in sessions:
        charger = await db.get(Charger, candidate.charger_id, with_for_update=True)
        if charger is None:
            continue

        session = await db.scalar(
            select(ChargingSession)
            .where(ChargingSession.id == candidate.id)
            .with_for_update()
        )
        if session is None or session.status != "charging":
            continue

        ended_at = session.start_time + max_duration
        await settle_session(db, charger, session, ended_at)
        stopped += 1

    return stopped


async def run_cycle() -> None:
    async with AsyncSessionLocal() as db:
        try:
            now = datetime.now(timezone.utc)
            stopped = await auto_stop_for_next_reservation(db, now)
            stopped += await auto_stop_expired_sessions(db, now)
            forfeited = await forfeit_no_show(db, now)
            await reconcile_all(db)
            await db.commit()
            if stopped or forfeited:
                logger.info(
                    "Ticker: ngắt %s phiên, thu cọc %s lịch không đến", stopped, forfeited
                )
        except Exception:
            await db.rollback()
            logger.exception("Ticker gặp lỗi, đã rollback chu kỳ này")


async def ticker_loop(stop_event: asyncio.Event) -> None:
    logger.info("Background ticker khởi động (chu kỳ %ss)", settings.tick_interval_seconds)
    while not stop_event.is_set():
        await run_cycle()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=settings.tick_interval_seconds)
        except asyncio.TimeoutError:
            continue
    logger.info("Background ticker đã dừng")
