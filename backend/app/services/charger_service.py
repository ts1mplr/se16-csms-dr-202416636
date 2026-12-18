"""Nghiệp vụ quản trị trạm/trụ và UC-09 (chuyển trụ offline)."""

from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import queries, transaction
from ..models import Charger
from .pricing import money
from .refund import FORCED_REFUND
from .session_service import settle_session


async def reconcile_charger(db: AsyncSession, charger: Charger) -> Charger:
    """Đồng bộ trạng thái trụ theo thực tế phiên sạc (bỏ qua trụ offline)."""
    if charger.status == "offline":
        return charger
    has_session = await queries.sessions.has_active_by_charger(db, charger.id)
    charger.status = "charging" if has_session else "available"
    return charger


async def set_offline(db: AsyncSession, charger_id: int, reason: str) -> tuple[Charger, int, int]:
    """UC-09: chuyển trụ sang offline trong đúng 1 transaction.

    Trả về ``(charger, số phiên bị ngắt, số lịch đặt được hoàn cọc)``.
    """
    from .ticker import synchronize
    await synchronize(db)
    charger = await db.scalar(
        select(Charger).where(Charger.id == charger_id).with_for_update()
    )
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")
    if charger.status == "offline":
        return charger, 0, 0

    now = datetime.now(timezone.utc)
    stopped_sessions = 0
    refunded_reservations = 0

    async with transaction(db):
        session = await queries.sessions.get_active_by_charger(
            db, charger.id, for_update=True
        )
        if session is not None:
            refunded_reservations += int(session.reservation_id is not None)
            await settle_session(db, charger, session, now, free_of_charge=True)
            stopped_sessions = 1

        reservations = await queries.reservations.list_booked_by_charger(
            db, charger.id, for_update=True
        )
        for reservation in reservations:
            account = await queries.users.get_user(
                db, reservation.user_id, for_update=True
            )
            refund = FORCED_REFUND.refund(reservation.deposit_amount, 0)
            if account is not None:
                queries.payments.record(db, account, "refund", refund, reservation_id=reservation.id)
            reservation.refund_amount = refund
            reservation.status = "fault"
            refunded_reservations += 1

        charger.status_reason = reason
        charger.status = "offline"

    await db.refresh(charger)
    return charger, stopped_sessions, refunded_reservations


async def set_available(db: AsyncSession, charger_id: int, reason: str) -> Charger:
    """Mở lại trụ (available) và đồng bộ trạng thái theo phiên sạc thực tế."""
    from .ticker import synchronize
    await synchronize(db)
    charger = await db.scalar(
        select(Charger).where(Charger.id == charger_id).with_for_update()
    )
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")
    if charger.status == "offline":
        charger.status_reason = reason
        charger.status = "available"

    async with transaction(db):
        await reconcile_charger(db, charger)

    await db.refresh(charger)
    return charger


__all__ = ["reconcile_charger", "set_available", "set_offline"]
