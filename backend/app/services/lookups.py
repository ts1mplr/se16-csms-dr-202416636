from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Charger, ChargingSession, Reservation, Station


async def get_charging_session(
    db: AsyncSession, charger_id: int, *, lock: bool = False
) -> ChargingSession | None:
    stmt = select(ChargingSession).where(
        ChargingSession.charger_id == charger_id,
        ChargingSession.status == "charging",
    )
    if lock:
        stmt = stmt.with_for_update()
    return await db.scalar(stmt.limit(1))


async def has_charging_session(db: AsyncSession, charger_id: int) -> bool:
    count = await db.scalar(
        select(func.count())
        .select_from(ChargingSession)
        .where(
            ChargingSession.charger_id == charger_id,
            ChargingSession.status == "charging",
        )
    )
    return bool(count)


async def get_price_per_hour(db: AsyncSession, charger: Charger) -> Decimal:
    price = await db.scalar(
        select(Station.price_per_hour).where(Station.id == charger.station_id)
    )
    if price is None:
        raise RuntimeError(f"Không tìm thấy trạm của trụ {charger.id}")
    return Decimal(price)


async def get_reservation_in_window(
    db: AsyncSession, charger_id: int, at: datetime
) -> Reservation | None:
    return await db.scalar(
        select(Reservation)
        .where(
            Reservation.charger_id == charger_id,
            Reservation.status == "booked",
            Reservation.start_time <= at,
            Reservation.end_time > at,
        )
        .order_by(Reservation.start_time)
        .limit(1)
    )


async def get_next_booked_reservation(
    db: AsyncSession, charger_id: int, after: datetime
) -> Reservation | None:
    return await db.scalar(
        select(Reservation)
        .where(
            Reservation.charger_id == charger_id,
            Reservation.status == "booked",
            Reservation.start_time > after,
        )
        .order_by(Reservation.start_time)
        .limit(1)
    )


async def find_session_reservation(
    db: AsyncSession, session: ChargingSession
) -> Reservation | None:
    """Suy ra lượt đặt trước mà phiên sạc đang dùng (không thêm cột vào bảng sessions).

    Ưu tiên lượt đặt có khung giờ chứa start_time của phiên; nếu người dùng
    bắt đầu sạc sớm hơn khung giờ của mình thì lấy lượt đặt gần nhất sắp tới.
    """
    if session.user_id is None:
        return None

    base = (
        select(Reservation)
        .where(
            Reservation.charger_id == session.charger_id,
            Reservation.user_id == session.user_id,
            Reservation.status == "booked",
        )
        .order_by(Reservation.start_time)
    )

    containing = await db.scalar(
        base.where(
            Reservation.start_time <= session.start_time,
            Reservation.end_time > session.start_time,
        ).limit(1)
    )
    if containing is not None:
        return containing

    return await db.scalar(
        base.where(
            Reservation.start_time > session.start_time,
            Reservation.end_time > session.start_time,
        ).limit(1)
    )
