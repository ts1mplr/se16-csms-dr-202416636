from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Station
from .base import BaseRepository


class StationRepository(BaseRepository[Station]):
    """Truy xuất và thao tác dữ liệu bảng ``stations``."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db, Station)

    async def get_by_address(self, address: str) -> Station | None:
        return await self.db.scalar(select(Station).where(Station.address == address))

    async def list_all_ordered(self) -> list[Station]:
        return list((await self.db.scalars(select(Station).order_by(Station.address))).all())

    async def count_all(self) -> int:
        return await self.db.scalar(select(func.count()).select_from(Station)) or 0

    def create(
        self,
        address: str,
        lat: Decimal,
        lon: Decimal,
        price_per_hour: Decimal,
    ) -> Station:
        station = Station(
            address=address,
            lat=lat,
            lon=lon,
            price_per_hour=price_per_hour,
        )
        return self.add(station)
