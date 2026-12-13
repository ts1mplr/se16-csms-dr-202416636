from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Charger, ChargingSession, Reservation
from ..repositories import ChargerRepository, ReservationRepository, SessionRepository


async def get_charging_session(
    db: AsyncSession, charger_id: int, *, lock: bool = False
) -> ChargingSession | None:
    return await SessionRepository(db).get_active_by_charger(
        charger_id, for_update=lock
    )


async def has_charging_session(db: AsyncSession, charger_id: int) -> bool:
    return await SessionRepository(db).has_active_by_charger(charger_id)


async def get_price_per_hour(db: AsyncSession, charger: Charger) -> Decimal:
    price = await ChargerRepository(db).get_station_price_per_hour(charger.station_id)
    if price is None:
        raise RuntimeError(f"Không tìm thấy trạm của trụ {charger.id}")
    return price


async def get_reservation_in_window(
    db: AsyncSession, charger_id: int, at: datetime
) -> Reservation | None:
    return await ReservationRepository(db).get_in_window(charger_id, at)


async def get_next_booked_reservation(
    db: AsyncSession, charger_id: int, after: datetime
) -> Reservation | None:
    return await ReservationRepository(db).get_next_booked(charger_id, after)


async def find_session_reservation(
    db: AsyncSession, session: ChargingSession
) -> Reservation | None:
    """Suy ra lượt đặt trước mà phiên sạc đang dùng (không thêm cột vào bảng sessions)."""
    if session.user_id is None:
        return None
    return await ReservationRepository(db).find_for_session(
        session.charger_id, session.user_id, session.start_time
    )
