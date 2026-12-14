"""Truy vấn bảng ``payment`` (sổ cái thanh toán)."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import Charger, ChargingSession, Payment, Station, User


async def get_payment_by_session_id(
    db: AsyncSession, session_id: int
) -> Payment | None:
    return await db.scalar(select(Payment).where(Payment.session_id == session_id))


async def list_user_payments_with_details(
    db: AsyncSession, user_id: int
) -> list[tuple[Payment, str, str]]:
    rows = (
        await db.execute(
            select(Payment, Charger.code, Station.address)
            .join(ChargingSession, ChargingSession.id == Payment.session_id)
            .join(Charger, Charger.id == ChargingSession.charger_id)
            .join(Station, Station.id == Charger.station_id)
            .where(Payment.user_id == user_id)
            .order_by(Payment.paid_at.desc().nulls_last(), Payment.id.desc())
        )
    ).all()
    return [(row[0], str(row[1]), str(row[2])) for row in rows]


async def list_all_payments_with_details(
    db: AsyncSession, limit: int
) -> list[tuple[Payment, str, str, str | None]]:
    rows = (
        await db.execute(
            select(Payment, Charger.code, Station.address, User.username)
            .join(ChargingSession, ChargingSession.id == Payment.session_id)
            .join(Charger, Charger.id == ChargingSession.charger_id)
            .join(Station, Station.id == Charger.station_id)
            .outerjoin(User, User.id == Payment.user_id)
            .order_by(Payment.paid_at.desc().nulls_last(), Payment.id.desc())
            .limit(limit)
        )
    ).all()
    return [
        (row[0], str(row[1]), str(row[2]), str(row[3]) if row[3] is not None else None)
        for row in rows
    ]


async def sum_revenue(db: AsyncSession) -> Decimal:
    total = await db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)))
    return Decimal(total or 0)


async def create_payment(
    db: AsyncSession,
    session_id: int,
    user_id: int | None,
    amount: Decimal,
    paid_at: datetime | None,
) -> Payment:
    payment = Payment(
        session_id=session_id, user_id=user_id, amount=amount, paid_at=paid_at
    )
    db.add(payment)
    return payment


__all__ = [
    "create_payment",
    "get_payment_by_session_id",
    "list_all_payments_with_details",
    "list_user_payments_with_details",
    "sum_revenue",
]
