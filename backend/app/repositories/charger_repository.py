from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Charger, Station
from .base import BaseRepository


class ChargerRepository(BaseRepository[Charger]):
    """Truy xuất và thao tác dữ liệu bảng ``chargers``."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db, Charger)

    async def list_all(self) -> list[Charger]:
        return list((await self.db.scalars(select(Charger))).all())

    async def list_by_station(self, station_id: int) -> list[Charger]:
        return list(
            (
                await self.db.scalars(
                    select(Charger)
                    .where(Charger.station_id == station_id)
                    .order_by(Charger.code)
                )
            ).all()
        )

    async def list_by_station_ids(self, station_ids: list[int]) -> list[Charger]:
        if not station_ids:
            return []
        return list(
            (
                await self.db.scalars(
                    select(Charger).where(Charger.station_id.in_(station_ids))
                )
            ).all()
        )

    async def list_ids_by_station(self, station_id: int) -> list[int]:
        return list(
            (
                await self.db.scalars(
                    select(Charger.id).where(Charger.station_id == station_id)
                )
            ).all()
        )

    async def list_codes_by_station(self, station_id: int) -> set[str]:
        return set(
            (
                await self.db.scalars(
                    select(Charger.code).where(Charger.station_id == station_id)
                )
            ).all()
        )

    async def exists_code_in_station(
        self,
        station_id: int,
        code: str,
        *,
        exclude_charger_id: int | None = None,
    ) -> bool:
        stmt = select(Charger.id).where(
            Charger.station_id == station_id,
            Charger.code == code,
        )
        if exclude_charger_id is not None:
            stmt = stmt.where(Charger.id != exclude_charger_id)
        return (await self.db.scalar(stmt.limit(1))) is not None

    async def get_station_price_per_hour(self, station_id: int) -> Decimal | None:
        price = await self.db.scalar(
            select(Station.price_per_hour).where(Station.id == station_id)
        )
        return Decimal(price) if price is not None else None

    async def get_charger_and_station_info(
        self, charger_id: int
    ) -> tuple[str, str, Decimal, int] | None:
        """Trả về ``(charger.code, station.address, station.price_per_hour, charger.station_id)``."""
        row = (
            await self.db.execute(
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

    async def count_all(self) -> int:
        return await self.db.scalar(select(func.count()).select_from(Charger)) or 0

    async def count_by_status(self) -> dict[str, int]:
        rows = (
            await self.db.execute(select(Charger.status, func.count()).group_by(Charger.status))
        ).all()
        return {str(row[0]): int(row[1]) for row in rows}

    def create(
        self,
        station_id: int,
        code: str,
        *,
        status: str = "available",
    ) -> Charger:
        charger = Charger(station_id=station_id, code=code, status=status)
        return self.add(charger)
