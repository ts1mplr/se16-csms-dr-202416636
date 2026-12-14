"""Nghiệp vụ đặt chỗ và huỷ lịch (UC-03, UC-04)."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.config import settings
from ..db import queries, transaction
from ..models import Charger, Reservation, User
from .pricing import compute_amount, ensure_utc, money
from .refund import compute_cancel_refund
from .session_service import get_price_per_hour


async def create_reservation(
    db: AsyncSession,
    user: User,
    charger_id: int,
    start_time: datetime,
    end_time: datetime,
) -> tuple[Reservation, Decimal]:
    """Tạo lịch đặt trước, tính và trừ tiền cọc ngay khi đặt."""
    start = ensure_utc(start_time)
    end = ensure_utc(end_time)
    now = datetime.now(timezone.utc)

    if end <= start:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Thời gian kết thúc phải sau thời gian bắt đầu.",
        )

    duration_minutes = (end - start).total_seconds() / 60
    if duration_minutes < settings.min_reservation_minutes:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Thời lượng đặt trước tối thiểu {settings.min_reservation_minutes} phút.",
        )
    if duration_minutes > settings.max_reservation_hours * 60:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Thời lượng đặt trước tối đa {settings.max_reservation_hours} giờ.",
        )
    if start < now + timedelta(hours=1) - timedelta(seconds=5):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Chỉ được đặt trước ít nhất 1 tiếng."
        )

    # Khoá trụ để hai yêu cầu đồng thời không cùng đặt một khung giờ (EB-07).
    charger = await db.scalar(
        select(Charger).where(Charger.id == charger_id).with_for_update()
    )
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")
    if charger.status == "offline":
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Trụ sạc đang bảo trì, không thể đặt trước."
        )

    if await queries.reservations.has_overlap(db, charger_id, start, end):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Khung giờ này đã có người đặt trước trên trụ sạc.",
        )

    price = await get_price_per_hour(db, charger)
    deposit = compute_amount(start, end, price)

    locked_user = await queries.users.get_user(db, user.id, for_update=True)
    if locked_user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Không tìm thấy tài khoản.")
    if Decimal(locked_user.balance) < deposit:
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED,
            f"Số dư không đủ để đặt cọc. Cần {deposit:,.2f} ₫, "
            f"hiện có {Decimal(locked_user.balance):,.2f} ₫.",
        )

    async with transaction(db):
        locked_user.balance = money(Decimal(locked_user.balance) - deposit)
        reservation = await queries.reservations.create_reservation(
            db,
            user_id=locked_user.id,
            charger_id=charger_id,
            start_time=start,
            end_time=end,
            deposit_amount=deposit,
        )

    await db.refresh(reservation)
    return reservation, Decimal(locked_user.balance)


async def cancel_reservation(
    db: AsyncSession, user: User, reservation_id: int
) -> tuple[Reservation, Decimal]:
    """Huỷ lịch đặt trước và hoàn cọc theo Strategy Pattern (100% hoặc 50%)."""
    preview = await queries.reservations.get_reservation(db, reservation_id)
    if preview is None or preview.user_id != user.id:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Không tìm thấy lịch đặt của bạn."
        )

    charger = await db.scalar(
        select(Charger).where(Charger.id == preview.charger_id).with_for_update()
    )
    reservation = await queries.reservations.get_reservation(
        db, reservation_id, for_update=True
    )
    if reservation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lịch đặt.")
    if reservation.status != "booked":
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Lịch đặt này đã đóng, không thể huỷ."
        )

    now = datetime.now(timezone.utc)
    if now >= reservation.start_time:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Đã tới giờ bắt đầu, không thể huỷ lịch đặt trước.",
        )

    deposit = money(reservation.deposit_amount)
    remaining_seconds = (reservation.start_time - now).total_seconds()
    refund = compute_cancel_refund(deposit, remaining_seconds)

    locked_user = await queries.users.get_user(
        db, reservation.user_id, for_update=True
    )
    if locked_user is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Không tìm thấy tài khoản đặt lịch."
        )

    async with transaction(db):
        locked_user.balance = money(Decimal(locked_user.balance) + refund)
        reservation.refund_amount = refund
        reservation.status = "closed"

        if charger is not None:
            from .charger_service import reconcile_charger

            await reconcile_charger(db, charger)

    await db.refresh(reservation)
    return reservation, Decimal(locked_user.balance)


__all__ = ["cancel_reservation", "create_reservation"]
