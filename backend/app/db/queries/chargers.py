"""Truy vấn bảng ``chargers`` (và đọc giá từ bảng ``stations``)."""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import Charger, Station


async def get_charger(
    db: AsyncSession, charger_id: int, *, for_update: bool = False
) -> Charger | None:
    return await db.get(Charger, charger_id, with_for_update=for_update)


async def list_chargers(db: AsyncSession) -> list[Charger]:
    result = await db.scalars(select(Charger))
    return list(result.all())


async def list_chargers_by_station(
    db: AsyncSession, station_id: int
) -> list[Charger]:
    result = await db.scalars(
        select(Charger).where(Charger.station_id == station_id).order_by(Charger.code)
    )
    return list(result.all())


async def list_chargers_by_station_ids(
    db: AsyncSession, station_ids: list[int]
) -> list[Charger]:
    if not station_ids:
        return []
    result = await db.scalars(select(Charger).where(Charger.station_id.in_(station_ids)))
    return list(result.all())


async def list_charger_ids_by_station(db: AsyncSession, station_id: int) -> list[int]:
    result = await db.scalars(select(Charger.id).where(Charger.station_id == station_id))
    return list(result.all())


async def list_charger_codes_by_station(
    db: AsyncSession, station_id: int
) -> set[str]:
    result = await db.scalars(select(Charger.code).where(Charger.station_id == station_id))
    return set(result.all())


async def charger_code_exists(
    db: AsyncSession,
    station_id: int,
    code: str,
    *,
    exclude_charger_id: int | None = None,
) -> bool:
    stmt = select(Charger.id).where(
        Charger.station_id == station_id, Charger.code == code
    )
    if exclude_charger_id is not None:
        stmt = stmt.where(Charger.id != exclude_charger_id)
    return (await db.scalar(stmt.limit(1))) is not None


async def get_station_price(db: AsyncSession, station_id: int) -> Decimal | None:
    price = await db.scalar(
        select(Station.price_per_hour).where(Station.id == station_id)
    )
    return Decimal(price) if price is not None else None


async def get_charger_with_station(
    db: AsyncSession, charger_id: int
) -> tuple[str, str, Decimal, int] | None:
    """Trả về ``(charger.code, station.address, station.price_per_hour, station_id)``."""
    row = (
        await db.execute(
            select(
                Charger.code,
                Station.address,
                Station.price_per_hour,
                Charger.station_id,
            )
            .join(Station, Station.id == Charger.station_id)
            .where(Charger.id == charger_id)
        )
    ).first()
    if row is None:
        return None
    return str(row[0]), str(row[1]), Decimal(row[2]), int(row[3])


async def count_chargers(db: AsyncSession) -> int:
    return await db.scalar(select(func.count()).select_from(Charger)) or 0


async def count_chargers_by_status(db: AsyncSession) -> dict[str, int]:
    rows = (
        await db.execute(select(Charger.status, func.count()).group_by(Charger.status))
    ).all()
    return {str(row[0]): int(row[1]) for row in rows}


async def create_charger(
    db: AsyncSession, station_id: int, code: str, *, status: str = "available"
) -> Charger:
    charger = Charger(station_id=station_id, code=code, status=status)
    db.add(charger)
    return charger


__all__ = [
    "charger_code_exists",
    "count_chargers",
    "count_chargers_by_status",
    "create_charger",
    "get_charger",
    "get_charger_with_station",
    "get_station_price",
    "list_charger_codes_by_station",
    "list_charger_ids_by_station",
    "list_chargers",
    "list_chargers_by_station",
    "list_chargers_by_station_ids",
]
