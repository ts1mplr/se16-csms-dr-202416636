import asyncio
import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import AsyncSessionLocal
from ..repositories import ChargerRepository, ReservationRepository, SessionRepository
from . import lookups
from .charger_service import reconcile_charger
from .session_service import settle_session

logger = logging.getLogger(__name__)


async def auto_stop_for_next_reservation(db: AsyncSession, now: datetime) -> int:
    """UC-07: ngắt phiên khi chạm mốc start_time của lượt đặt kế tiếp của người khác."""
    charger_repo = ChargerRepository(db)
    session_repo = SessionRepository(db)
    reservation_repo = ReservationRepository(db)

    sessions = await session_repo.list_charging()

    stopped = 0
    for candidate in sessions:
        charger = await charger_repo.get_by_id(candidate.charger_id, for_update=True)
        if charger is None:
            continue

        session = await session_repo.get_by_id(candidate.id, for_update=True)
        if session is None or session.status != "charging":
            continue

        own_reservation = await lookups.find_session_reservation(db, session)
        next_reservation = await reservation_repo.get_next_blocking_for_session(
            session.charger_id,
            session.start_time,
            session.user_id,
            now,
            exclude_reservation_id=own_reservation.id if own_reservation is not None else None,
        )
        if next_reservation is None:
            continue

        ended_at = max(next_reservation.start_time, session.start_time)
        await settle_session(db, charger, session, ended_at)
        stopped += 1

    return stopped


async def forfeit_no_show(db: AsyncSession, now: datetime) -> int:
    """EB-03: quá end_time mà chủ lịch không tới sạc -> mất 100% cọc."""
    charger_repo = ChargerRepository(db)
    session_repo = SessionRepository(db)
    reservation_repo = ReservationRepository(db)

    reservations = await reservation_repo.list_expired_booked(now, for_update=True)

    forfeited = 0
    for reservation in reservations:
        attended = await session_repo.has_attended_reservation(
            reservation.charger_id,
            reservation.user_id,
            reservation.start_time,
            reservation.end_time,
        )
        if attended:
            continue

        reservation.refund_amount = Decimal("0.00")
        reservation.status = "closed"

        charger = await charger_repo.get_by_id(reservation.charger_id, for_update=True)
        if charger is not None:
            await reconcile_charger(db, charger)
        forfeited += 1

    return forfeited


async def reconcile_all(db: AsyncSession) -> None:
    chargers = await ChargerRepository(db).list_all()
    for charger in chargers:
        await reconcile_charger(db, charger)


async def auto_stop_expired_sessions(db: AsyncSession, now: datetime) -> int:
    """Ngắt mọi phiên sạc đã vượt quá thời lượng tối đa 2 giờ."""
    max_duration = timedelta(hours=2)
    charger_repo = ChargerRepository(db)
    session_repo = SessionRepository(db)

    sessions = await session_repo.list_expired_charging(now - max_duration)

    stopped = 0
    for candidate in sessions:
        charger = await charger_repo.get_by_id(candidate.charger_id, for_update=True)
        if charger is None:
            continue

        session = await session_repo.get_by_id(candidate.id, for_update=True)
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
