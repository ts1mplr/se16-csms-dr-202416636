"""Truy vấn bảng ``payment`` (sổ cái thanh toán)."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import Charger, ChargingSession, Transaction, Station, User, Reservation


async def get_payment_by_session_id(
    db: AsyncSession, session_id: int
) -> Transaction | None:
    return await db.scalar(select(Transaction).where(Transaction.session_id == session_id))


async def list_user_payments_with_details(
    db: AsyncSession, user_id: int
) -> list[tuple[Transaction, str, str]]:
    rows = (
        await db.execute(
            select(Transaction, Charger.code, Station.address)
            .outerjoin(ChargingSession, ChargingSession.id == Transaction.session_id)
            .outerjoin(Reservation, Reservation.id == Transaction.reservation_id)
            .outerjoin(Charger, Charger.id == func.coalesce(ChargingSession.charger_id, Reservation.charger_id))
            .outerjoin(Station, Station.id == Charger.station_id)
            .where(Transaction.user_id == user_id)
            .order_by(Transaction.paid_at.desc().nulls_last(), Transaction.id.desc())
        )
    ).all()
    return [(row[0], row[1], row[2]) for row in rows]


async def list_all_payments_with_details(
    db: AsyncSession, limit: int
) -> list[tuple[Transaction, str, str, str | None]]:
    rows = (
        await db.execute(
            select(Transaction, Charger.code, Station.address, User.username)
            .outerjoin(ChargingSession, ChargingSession.id == Transaction.session_id)
            .outerjoin(Reservation, Reservation.id == Transaction.reservation_id)
            .outerjoin(Charger, Charger.id == func.coalesce(ChargingSession.charger_id, Reservation.charger_id))
            .outerjoin(Station, Station.id == Charger.station_id)
            .outerjoin(User, User.id == Transaction.user_id)
            .order_by(Transaction.paid_at.desc().nulls_last(), Transaction.id.desc())
            .limit(limit)
        )
    ).all()
    return [
        (row[0], row[1], row[2], str(row[3]) if row[3] is not None else None)
        for row in rows
    ]


async def sum_revenue(db: AsyncSession) -> Decimal:
    total = await db.scalar(select(func.coalesce(func.sum(ChargingSession.total_amount), 0)))
    return Decimal(total or 0)


def record(db, account, kind, amount, **links):
    movement = Transaction(user_id=account.id, kind=kind, amount=amount, **links)
    if links.get("status", "success") == "success":
        account.balance += amount
    db.add(movement)
    return movement


async def lookup(db, reference):
    return await db.scalar(select(Transaction).where(Transaction.external_ref == reference))
