"""Truy vấn bảng ``reservations``."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import Charger, Reservation, Station


async def get_reservation(
    db: AsyncSession, reservation_id: int, *, for_update: bool = False
) -> Reservation | None:
    return await db.get(Reservation, reservation_id, with_for_update=for_update)


async def get_overlap(
    db: AsyncSession, charger_id: int, start_time: datetime, end_time: datetime, user_id: int
) -> Reservation | None:
    return await db.scalar(
        select(Reservation)
        .where(
            (Reservation.charger_id == charger_id) | (Reservation.user_id == user_id),
            Reservation.status == "booked",
            Reservation.start_time < end_time,
            Reservation.end_time > start_time,
        )
        .order_by(Reservation.start_time)
        .limit(1)
    )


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


async def get_next_booked(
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


async def list_active_reservations_for_chargers(
    db: AsyncSession, charger_ids: list[int], now: datetime
) -> list[Reservation]:
    if not charger_ids:
        return []
    result = await db.scalars(
        select(Reservation)
        .where(
            Reservation.charger_id.in_(charger_ids),
            Reservation.status == "booked",
            Reservation.end_time > now,
        )
        .order_by(Reservation.start_time)
    )
    return list(result.all())


async def list_booked_by_charger(
    db: AsyncSession, charger_id: int, *, for_update: bool = False
) -> list[Reservation]:
    stmt = select(Reservation).where(
        Reservation.charger_id == charger_id,
        Reservation.status == "booked",
    )
    if for_update:
        stmt = stmt.with_for_update()
    return list((await db.scalars(stmt)).all())


async def list_expired_booked(
    db: AsyncSession, now: datetime, *, for_update: bool = False
) -> list[Reservation]:
    stmt = select(Reservation).where(
        Reservation.status == "booked",
        Reservation.end_time <= now,
    )
    if for_update:
        stmt = stmt.with_for_update()
    return list((await db.scalars(stmt)).all())


async def list_user_reservations_with_details(
    db: AsyncSession, user_id: int
) -> list[tuple[Reservation, str, str]]:
    rows = (
        await db.execute(
            select(Reservation, Charger.code, Station.address)
            .join(Charger, Charger.id == Reservation.charger_id)
            .join(Station, Station.id == Charger.station_id)
            .where(Reservation.user_id == user_id)
            .order_by(Reservation.start_time.desc())
        )
    ).all()
    return [(row[0], str(row[1]), str(row[2])) for row in rows]


async def list_all_reservations_with_details(
    db: AsyncSession, limit: int
) -> list[tuple[Reservation, str, str]]:
    rows = (
        await db.execute(
            select(Reservation, Charger.code, Station.address)
            .join(Charger, Charger.id == Reservation.charger_id)
            .join(Station, Station.id == Charger.station_id)
            .order_by(Reservation.start_time.desc())
            .limit(limit)
        )
    ).all()
    return [(row[0], str(row[1]), str(row[2])) for row in rows]


async def count_reservations_for_chargers(
    db: AsyncSession, charger_ids: list[int]
) -> int:
    if not charger_ids:
        return 0
    return (
        await db.scalar(
            select(func.count())
            .select_from(Reservation)
            .where(Reservation.charger_id.in_(charger_ids))
        )
        or 0
    )


async def count_booked_reservations(db: AsyncSession) -> int:
    return (
        await db.scalar(
            select(func.count())
            .select_from(Reservation)
            .where(Reservation.status == "booked")
        )
        or 0
    )


async def sum_refunded(db: AsyncSession) -> Decimal:
    total = await db.scalar(select(func.coalesce(func.sum(Reservation.refund_amount), 0)))
    return Decimal(total or 0)


async def create_reservation(
    db: AsyncSession,
    user_id: int,
    charger_id: int,
    start_time: datetime,
    end_time: datetime,
    deposit_amount: Decimal,
    *,
    refund_amount: Decimal = Decimal("0.00"),
    status: str = "booked",
) -> Reservation:
    reservation = Reservation(
        user_id=user_id,
        charger_id=charger_id,
        start_time=start_time,
        end_time=end_time,
        deposit_amount=deposit_amount,
        refund_amount=refund_amount,
        status=status,
    )
    db.add(reservation)
    return reservation


__all__ = [
    "count_booked_reservations",
    "count_reservations_for_chargers",
    "create_reservation",
    "get_next_booked",
    "get_reservation",
    "get_reservation_in_window",
    "get_overlap",
    "list_active_reservations_for_chargers",
    "list_all_reservations_with_details",
    "list_booked_by_charger",
    "list_expired_booked",
    "list_user_reservations_with_details",
    "sum_refunded",
]
