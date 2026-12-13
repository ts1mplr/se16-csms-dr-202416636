from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Charger
from ..repositories import (
    ChargerRepository,
    ReservationRepository,
    SessionRepository,
    UserRepository,
)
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
    charger_repo = ChargerRepository(db)
    session_repo = SessionRepository(db)
    reservation_repo = ReservationRepository(db)
    user_repo = UserRepository(db)

    charger = await charger_repo.get_by_id(charger_id, for_update=True)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")
    if charger.status == "offline":
        return charger, 0, 0

    now = datetime.now(timezone.utc)

    session = await session_repo.get_active_by_charger(charger.id, for_update=True)
    stopped_sessions = 0
    if session is not None:
        # Hoàn 100%: user không bị thu phí phiên, khách vãng lai không bị tính tiền.
        await settle_session(db, charger, session, now, free_of_charge=True)
        stopped_sessions = 1

    reservations = await reservation_repo.list_booked_by_charger(
        charger.id, for_update=True
    )

    refunded_reservations = 0
    for reservation in reservations:
        account = await user_repo.get_by_id(reservation.user_id, for_update=True)
        refund = money(reservation.deposit_amount)
        if account is not None:
            account.balance = money(Decimal(account.balance) + refund)
        reservation.refund_amount = refund
        reservation.status = "closed"
        refunded_reservations += 1

    charger.status = "offline"
    await charger_repo.commit()
    await charger_repo.refresh(charger)
    return charger, stopped_sessions, refunded_reservations


async def set_available(db: AsyncSession, charger_id: int) -> Charger:
    charger_repo = ChargerRepository(db)
    charger = await charger_repo.get_by_id(charger_id, for_update=True)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")
    if charger.status == "offline":
        charger.status = "available"
    await reconcile_charger(db, charger)
    await charger_repo.commit()
    await charger_repo.refresh(charger)
    return charger
