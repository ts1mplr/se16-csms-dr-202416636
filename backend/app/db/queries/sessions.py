"""Truy vấn bảng ``sessions`` (phiên sạc thời gian thực)."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import Charger, ChargingSession, Station


async def get_session(
    db: AsyncSession, session_id: int, *, for_update: bool = False
) -> ChargingSession | None:
    return await db.get(ChargingSession, session_id, with_for_update=for_update)


async def get_active_by_charger(
    db: AsyncSession, charger_id: int, *, for_update: bool = False
) -> ChargingSession | None:
    stmt = select(ChargingSession).where(
        ChargingSession.charger_id == charger_id,
        ChargingSession.status == "charging",
    )
    if for_update:
        stmt = stmt.with_for_update()
    return await db.scalar(stmt.limit(1))


async def has_active_by_charger(db: AsyncSession, charger_id: int) -> bool:
    count = await db.scalar(
        select(func.count())
        .select_from(ChargingSession)
        .where(
            ChargingSession.charger_id == charger_id,
            ChargingSession.status == "charging",
        )
    )
    return bool(count)


async def list_active_by_chargers(
    db: AsyncSession, charger_ids: list[int]
) -> list[ChargingSession]:
    if not charger_ids:
        return []
    result = await db.scalars(
        select(ChargingSession).where(
            ChargingSession.charger_id.in_(charger_ids),
            ChargingSession.status == "charging",
        )
    )
    return list(result.all())


async def list_charging(db: AsyncSession) -> list[ChargingSession]:
    result = await db.scalars(
        select(ChargingSession).where(ChargingSession.status == "charging")
    )
    return list(result.all())


async def list_expired_charging(
    db: AsyncSession, started_before_or_at: datetime
) -> list[ChargingSession]:
    result = await db.scalars(
        select(ChargingSession).where(
            ChargingSession.status == "charging",
            ChargingSession.start_time <= started_before_or_at,
        )
    )
    return list(result.all())


async def has_attended_reservation(
    db: AsyncSession,
    charger_id: int,
    user_id: int,
    window_start: datetime,
    window_end: datetime,
) -> bool:
    count = await db.scalar(
        select(func.count())
        .select_from(ChargingSession)
        .where(
            ChargingSession.charger_id == charger_id,
            ChargingSession.user_id == user_id,
            ChargingSession.start_time < window_end,
            or_(
                ChargingSession.end_time.is_(None),
                ChargingSession.end_time > window_start,
            ),
        )
    )
    return bool(count)


async def list_user_sessions_with_details(
    db: AsyncSession, user_id: int
) -> list[tuple[ChargingSession, str, str, Decimal, int]]:
    rows = (
        await db.execute(
            select(
                ChargingSession,
                Charger.code,
                Station.address,
                Station.price_per_hour,
                Charger.station_id,
            )
            .join(Charger, Charger.id == ChargingSession.charger_id)
            .join(Station, Station.id == Charger.station_id)
            .where(ChargingSession.user_id == user_id)
            .order_by(ChargingSession.start_time.desc())
        )
    ).all()
    return [(row[0], str(row[1]), str(row[2]), Decimal(row[3]), int(row[4])) for row in rows]


async def list_all_sessions_with_details(
    db: AsyncSession, limit: int
) -> list[tuple[ChargingSession, str, str, Decimal]]:
    rows = (
        await db.execute(
            select(
                ChargingSession,
                Charger.code,
                Station.address,
                Station.price_per_hour,
            )
            .join(Charger, Charger.id == ChargingSession.charger_id)
            .join(Station, Station.id == Charger.station_id)
            .order_by(ChargingSession.start_time.desc())
            .limit(limit)
        )
    ).all()
    return [(row[0], str(row[1]), str(row[2]), Decimal(row[3])) for row in rows]


async def count_sessions_for_chargers(db: AsyncSession, charger_ids: list[int]) -> int:
    if not charger_ids:
        return 0
    return (
        await db.scalar(
            select(func.count())
            .select_from(ChargingSession)
            .where(ChargingSession.charger_id.in_(charger_ids))
        )
        or 0
    )


async def count_sessions_by_status(db: AsyncSession, status: str) -> int:
    return (
        await db.scalar(
            select(func.count())
            .select_from(ChargingSession)
            .where(ChargingSession.status == status)
        )
        or 0
    )


async def create_session(
    db: AsyncSession,
    charger_id: int,
    start_time: datetime,
    *,
    user_id: int | None = None,
    total_amount: Decimal = Decimal("0.00"),
    status: str = "charging",
) -> ChargingSession:
    session = ChargingSession(
        user_id=user_id,
        charger_id=charger_id,
        start_time=start_time,
        total_amount=total_amount,
        status=status,
    )
    db.add(session)
    return session


__all__ = [
    "count_sessions_by_status",
    "count_sessions_for_chargers",
    "create_session",
    "get_active_by_charger",
    "get_session",
    "has_active_by_charger",
    "has_attended_reservation",
    "list_active_by_chargers",
    "list_all_sessions_with_details",
    "list_charging",
    "list_expired_charging",
    "list_user_sessions_with_details",
]
