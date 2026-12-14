"""Truy vấn bảng ``stations``."""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import Station


async def get_station(
    db: AsyncSession, station_id: int, *, for_update: bool = False
) -> Station | None:
    return await db.get(Station, station_id, with_for_update=for_update)


async def get_station_by_address(db: AsyncSession, address: str) -> Station | None:
    return await db.scalar(select(Station).where(Station.address == address))


async def list_stations(db: AsyncSession) -> list[Station]:
    result = await db.scalars(select(Station).order_by(Station.address))
    return list(result.all())


async def create_station(
    db: AsyncSession,
    address: str,
    lat: Decimal,
    lon: Decimal,
    price_per_hour: Decimal,
) -> Station:
    station = Station(address=address, lat=lat, lon=lon, price_per_hour=price_per_hour)
    db.add(station)
    return station


async def count_stations(db: AsyncSession) -> int:
    return await db.scalar(select(func.count()).select_from(Station)) or 0


__all__ = [
    "count_stations",
    "create_station",
    "get_station",
    "get_station_by_address",
    "list_stations",
]
