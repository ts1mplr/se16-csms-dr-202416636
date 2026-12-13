from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Charger, ChargingSession, Station
from .base import BaseRepository


class SessionRepository(BaseRepository[ChargingSession]):
    """Truy xuất và thao tác dữ liệu bảng ``sessions``."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db, ChargingSession)

    async def get_active_by_charger(
        self, charger_id: int, *, for_update: bool = False
    ) -> ChargingSession | None:
        stmt = select(ChargingSession).where(
            ChargingSession.charger_id == charger_id,
            ChargingSession.status == "charging",
        )
        if for_update:
            stmt = stmt.with_for_update()
        return await self.db.scalar(stmt.limit(1))

    async def has_active_by_charger(self, charger_id: int) -> bool:
        count = await self.db.scalar(
            select(func.count())
            .select_from(ChargingSession)
            .where(
                ChargingSession.charger_id == charger_id,
                ChargingSession.status == "charging",
            )
        )
        return bool(count)

    async def list_active_by_chargers(
        self, charger_ids: list[int]
    ) -> list[ChargingSession]:
        if not charger_ids:
            return []
        return list(
            (
                await self.db.scalars(
                    select(ChargingSession).where(
                        ChargingSession.charger_id.in_(charger_ids),
                        ChargingSession.status == "charging",
                    )
                )
            ).all()
        )

    async def list_charging(self) -> list[ChargingSession]:
        return list(
            (
                await self.db.scalars(
                    select(ChargingSession).where(ChargingSession.status == "charging")
                )
            ).all()
        )

    async def list_expired_charging(
        self, started_before_or_at: datetime
    ) -> list[ChargingSession]:
        return list(
            (
                await self.db.scalars(
                    select(ChargingSession).where(
                        ChargingSession.status == "charging",
                        ChargingSession.start_time <= started_before_or_at,
                    )
                )
            ).all()
        )

    async def has_attended_reservation(
        self,
        charger_id: int,
        user_id: int,
        window_start: datetime,
        window_end: datetime,
    ) -> bool:
        count = await self.db.scalar(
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

    async def list_by_user_with_details(
        self, user_id: int
    ) -> list[tuple[ChargingSession, str, str, Decimal, int]]:
        rows = (
            await self.db.execute(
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
        return [
            (row[0], str(row[1]), str(row[2]), Decimal(row[3]), int(row[4]))
            for row in rows
        ]

    async def list_all_with_details(
        self, limit: int
    ) -> list[tuple[ChargingSession, str, str, Decimal]]:
        rows = (
            await self.db.execute(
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
        return [
            (row[0], str(row[1]), str(row[2]), Decimal(row[3])) for row in rows
        ]

    async def count_for_chargers(self, charger_ids: list[int]) -> int:
        if not charger_ids:
            return 0
        return (
            await self.db.scalar(
                select(func.count())
                .select_from(ChargingSession)
                .where(ChargingSession.charger_id.in_(charger_ids))
            )
            or 0
        )

    async def count_by_status(self, status: str) -> int:
        return (
            await self.db.scalar(
                select(func.count())
                .select_from(ChargingSession)
                .where(ChargingSession.status == status)
            )
            or 0
        )

    def create(
        self,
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
        return self.add(session)
