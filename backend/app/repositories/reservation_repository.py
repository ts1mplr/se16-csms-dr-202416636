from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Charger, Reservation, Station
from .base import BaseRepository


class ReservationRepository(BaseRepository[Reservation]):
    """Truy xuất và thao tác dữ liệu bảng ``reservations``."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db, Reservation)

    async def has_overlap(
        self, charger_id: int, start_time: datetime, end_time: datetime
    ) -> bool:
        overlap = await self.db.scalar(
            select(Reservation.id)
            .where(
                Reservation.charger_id == charger_id,
                Reservation.status == "booked",
                Reservation.start_time < end_time,
                Reservation.end_time > start_time,
            )
            .limit(1)
        )
        return overlap is not None

    async def get_in_window(
        self, charger_id: int, at: datetime
    ) -> Reservation | None:
        return await self.db.scalar(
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
        self, charger_id: int, after: datetime
    ) -> Reservation | None:
        return await self.db.scalar(
            select(Reservation)
            .where(
                Reservation.charger_id == charger_id,
                Reservation.status == "booked",
                Reservation.start_time > after,
            )
            .order_by(Reservation.start_time)
            .limit(1)
        )

    async def has_active_user_reservation(
        self, user_id: int, charger_id: int, now: datetime
    ) -> bool:
        res_id = await self.db.scalar(
            select(Reservation.id)
            .where(
                Reservation.user_id == user_id,
                Reservation.charger_id == charger_id,
                Reservation.status == "booked",
                Reservation.end_time > now,
            )
            .limit(1)
        )
        return res_id is not None

    async def find_for_session(
        self, charger_id: int, user_id: int, session_start_time: datetime
    ) -> Reservation | None:
        """Tìm lượt đặt trước đang dùng của phiên sạc (theo khung giờ chứa hoặc gần nhất)."""
        base = (
            select(Reservation)
            .where(
                Reservation.charger_id == charger_id,
                Reservation.user_id == user_id,
                Reservation.status == "booked",
            )
            .order_by(Reservation.start_time)
        )

        containing = await self.db.scalar(
            base.where(
                Reservation.start_time <= session_start_time,
                Reservation.end_time > session_start_time,
            ).limit(1)
        )
        if containing is not None:
            return containing

        return await self.db.scalar(
            base.where(
                Reservation.start_time > session_start_time,
                Reservation.end_time > session_start_time,
            ).limit(1)
        )

    async def get_next_blocking_for_session(
        self,
        charger_id: int,
        session_start_time: datetime,
        session_user_id: int | None,
        now: datetime,
        *,
        exclude_reservation_id: int | None = None,
    ) -> Reservation | None:
        """Tìm lượt đặt kế tiếp của người khác đã tới giờ bắt đầu (phục vụ UC-07)."""
        statement = select(Reservation).where(
            Reservation.charger_id == charger_id,
            Reservation.status == "booked",
            Reservation.start_time <= now,
            Reservation.start_time > session_start_time,
            Reservation.user_id.is_distinct_from(session_user_id),
        )
        if exclude_reservation_id is not None:
            statement = statement.where(Reservation.id != exclude_reservation_id)
        return await self.db.scalar(statement.order_by(Reservation.start_time).limit(1))

    async def list_active_for_chargers(
        self, charger_ids: list[int], now: datetime
    ) -> list[Reservation]:
        if not charger_ids:
            return []
        return list(
            (
                await self.db.scalars(
                    select(Reservation)
                    .where(
                        Reservation.charger_id.in_(charger_ids),
                        Reservation.status == "booked",
                        Reservation.end_time > now,
                    )
                    .order_by(Reservation.start_time)
                )
            ).all()
        )

    async def list_booked_by_charger(
        self, charger_id: int, *, for_update: bool = False
    ) -> list[Reservation]:
        stmt = select(Reservation).where(
            Reservation.charger_id == charger_id,
            Reservation.status == "booked",
        )
        if for_update:
            stmt = stmt.with_for_update()
        return list((await self.db.scalars(stmt)).all())

    async def list_expired_booked(
        self, now: datetime, *, for_update: bool = False
    ) -> list[Reservation]:
        stmt = select(Reservation).where(
            Reservation.status == "booked",
            Reservation.end_time <= now,
        )
        if for_update:
            stmt = stmt.with_for_update()
        return list((await self.db.scalars(stmt)).all())

    async def list_by_user_with_details(
        self, user_id: int
    ) -> list[tuple[Reservation, str, str]]:
        rows = (
            await self.db.execute(
                select(Reservation, Charger.code, Station.address)
                .join(Charger, Charger.id == Reservation.charger_id)
                .join(Station, Station.id == Charger.station_id)
                .where(Reservation.user_id == user_id)
                .order_by(Reservation.start_time.desc())
            )
        ).all()
        return [(row[0], str(row[1]), str(row[2])) for row in rows]

    async def list_all_with_details(
        self, limit: int
    ) -> list[tuple[Reservation, str, str]]:
        rows = (
            await self.db.execute(
                select(Reservation, Charger.code, Station.address)
                .join(Charger, Charger.id == Reservation.charger_id)
                .join(Station, Station.id == Charger.station_id)
                .order_by(Reservation.start_time.desc())
                .limit(limit)
            )
        ).all()
        return [(row[0], str(row[1]), str(row[2])) for row in rows]

    async def count_for_chargers(self, charger_ids: list[int]) -> int:
        if not charger_ids:
            return 0
        return (
            await self.db.scalar(
                select(func.count())
                .select_from(Reservation)
                .where(Reservation.charger_id.in_(charger_ids))
            )
            or 0
        )

    async def count_booked(self) -> int:
        return (
            await self.db.scalar(
                select(func.count())
                .select_from(Reservation)
                .where(Reservation.status == "booked")
            )
            or 0
        )

    async def sum_refunded(self) -> Decimal:
        total = await self.db.scalar(
            select(func.coalesce(func.sum(Reservation.refund_amount), 0))
        )
        return Decimal(total or 0)

    def create(
        self,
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
        return self.add(reservation)
