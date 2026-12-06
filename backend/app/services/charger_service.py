from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Charger, ChargingSession, Reservation, User
from . import lookups
from .pricing import money
from .session_service import settle_session


async def reconcile_charger(db: AsyncSession, charger: Charger) -> Charger:
    """Đồng bộ trạng thái trụ theo thực tế phiên sạc (bỏ qua trụ offline)."""
    if charger.status == "offline":
        return charger
    has_session = await lookups.has_charging_session(db, charger.id)
    charger.status = "charging" if has_session else "available"
    return charger


async def set_offline(db: AsyncSession, charger_id: int) -> tuple[Charger, int, int]:
    """UC-09: chuyển trụ sang offline trong đúng 1 transaction.

    Trả về (charger, số phiên bị ngắt, số lịch đặt được hoàn cọc).
    """
    charger = await db.get(Charger, charger_id, with_for_update=True)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")
    if charger.status == "offline":
        return charger, 0, 0

    now = datetime.now(timezone.utc)

    session = await db.scalar(
        select(ChargingSession)
        .where(
            ChargingSession.charger_id == charger.id,
            ChargingSession.status == "charging",
        )
        .with_for_update()
        .limit(1)
    )
    stopped_sessions = 0
    if session is not None:
        # Hoàn 100%: user không bị thu phí phiên, khách vãng lai không bị tính tiền.
        await settle_session(db, charger, session, now, free_of_charge=True)
        stopped_sessions = 1

    reservations = (
        await db.scalars(
            select(Reservation)
            .where(
                Reservation.charger_id == charger.id,
                Reservation.status == "booked",
            )
            .with_for_update()
        )
    ).all()

    refunded_reservations = 0
    for reservation in reservations:
        account = await db.get(User, reservation.user_id, with_for_update=True)
        refund = money(reservation.deposit_amount)
        if account is not None:
            account.balance = money(Decimal(account.balance) + refund)
        reservation.refund_amount = refund
        reservation.status = "closed"
        refunded_reservations += 1

    charger.status = "offline"
    await db.commit()
    await db.refresh(charger)
    return charger, stopped_sessions, refunded_reservations


async def set_available(db: AsyncSession, charger_id: int) -> Charger:
    charger = await db.get(Charger, charger_id, with_for_update=True)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")
    if charger.status == "offline":
        charger.status = "available"
    await reconcile_charger(db, charger)
    await db.commit()
    await db.refresh(charger)
    return charger
