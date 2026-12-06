from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models import Charger, ChargingSession, Payment, Reservation, User
from ..security import make_guest_token, verify_guest_token
from . import lookups
from .pricing import compute_amount, money


async def start_session(
    db: AsyncSession, charger_id: int, user: User | None
) -> tuple[ChargingSession, str | None, Decimal]:
    charger = await db.get(Charger, charger_id, with_for_update=True)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")

    now = datetime.now(timezone.utc)

    if charger.status == "offline":
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Trụ sạc đang bảo trì, không thể bắt đầu sạc."
        )

    active = await lookups.get_charging_session(db, charger_id)
    if active is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Trụ sạc đang có phiên sạc khác.")

    price = await lookups.get_price_per_hour(db, charger)
    reserved_now = await lookups.get_reservation_in_window(db, charger_id, now)

    if reserved_now is not None:
        if user is None or user.id != reserved_now.user_id:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "Trụ đang trong khung giờ đặt trước của người khác. Vui lòng chọn trụ khác.",
            )
    elif user is None:
        next_res = await lookups.get_next_booked_reservation(db, charger_id, now)
        if next_res is not None:
            minutes_left = (next_res.start_time - now).total_seconds() / 60
            if minutes_left < settings.guest_block_minutes:
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    f"Trụ sắp được giữ chỗ (còn {max(minutes_left, 0):.0f} phút). "
                    f"Khách vãng lai không thể bắt đầu sạc.",
                )
    else:
        own_reservation = await db.scalar(
            select(Reservation.id)
            .where(
                Reservation.user_id == user.id,
                Reservation.charger_id == charger_id,
                Reservation.status == "booked",
                Reservation.end_time > now,
            )
            .limit(1)
        )
        if own_reservation is None and Decimal(user.balance) < price:
            raise HTTPException(
                status.HTTP_402_PAYMENT_REQUIRED,
                f"Số dư không đủ cho 1 giờ sạc ({price:,.2f} ₫). Vui lòng nạp thêm tiền.",
            )

    session = ChargingSession(
        user_id=user.id if user is not None else None,
        charger_id=charger_id,
        start_time=now,
        total_amount=Decimal("0.00"),
        status="charging",
    )
    db.add(session)
    await db.flush()

    charger.status = "charging"

    await db.commit()
    await db.refresh(session)

    guest_token = make_guest_token(session.id, session.start_time) if user is None else None
    return session, guest_token, price


async def stop_session(
    db: AsyncSession,
    session_id: int,
    user: User | None,
    guest_token: str | None,
) -> tuple[ChargingSession, Payment]:
    preview = await db.get(ChargingSession, session_id)
    if preview is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy phiên sạc.")

    # Khoá theo đúng thứ tự charger -> session để tránh deadlock với ticker.
    charger = await db.get(Charger, preview.charger_id, with_for_update=True)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")

    session = await db.scalar(
        select(ChargingSession).where(ChargingSession.id == session_id).with_for_update()
    )
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy phiên sạc.")
    if session.status != "charging":
        raise HTTPException(status.HTTP_409_CONFLICT, "Phiên sạc này đã kết thúc.")

    if session.user_id is None:
        if not verify_guest_token(session.id, session.start_time, guest_token):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "Bạn không có quyền kết thúc phiên sạc của khách khác.",
            )
    elif user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Bạn cần đăng nhập để kết thúc phiên sạc này."
        )
    elif user.id != session.user_id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Bạn không phải người đang sạc trên trụ này."
        )

    payment = await settle_session(db, charger, session, datetime.now(timezone.utc))
    await db.commit()
    await db.refresh(session)
    return session, payment


async def settle_session(
    db: AsyncSession,
    charger: Charger,
    session: ChargingSession,
    ended_at: datetime,
    *,
    free_of_charge: bool = False,
) -> Payment:
    """Chốt phiên sạc: tính tiền, đối soát cọc, tạo payment và mở lại trụ.

    ``free_of_charge`` dùng cho UC-09 (admin chuyển trụ sang offline): không thu phí,
    hoàn 100% cọc còn hiệu lực của user.
    """
    price = await lookups.get_price_per_hour(db, charger)
    total = (
        Decimal("0.00")
        if free_of_charge
        else compute_amount(session.start_time, ended_at, price)
    )

    session.end_time = ended_at
    session.total_amount = total
    session.status = "completed"

    own_reservation = await lookups.find_session_reservation(db, session)
    paid_amount = total

    if session.user_id is None:
        paid_amount = total
    else:
        account = await db.get(User, session.user_id, with_for_update=True)
        if account is not None:
            if free_of_charge:
                if own_reservation is not None and own_reservation.status == "booked":
                    refund = money(own_reservation.deposit_amount)
                    account.balance = money(Decimal(account.balance) + refund)
                    own_reservation.refund_amount = refund
                    own_reservation.status = "closed"
                paid_amount = Decimal("0.00")
            elif own_reservation is not None:
                deposit = money(own_reservation.deposit_amount)
                if ended_at < own_reservation.end_time:
                    # Kết thúc sớm trong khung giờ đặt: cọc thanh toán phần thực dùng,
                    # phần dư được hoàn lại.
                    paid_amount = min(total, deposit)
                    refund = money(deposit - paid_amount)
                    account.balance = money(Decimal(account.balance) + refund)
                    own_reservation.refund_amount = refund
                else:
                    # Sạc quá giờ đặt: trừ thêm phần vượt quá cọc.
                    extra = max(Decimal("0.00"), money(total - deposit))
                    account.balance = money(Decimal(account.balance) - extra)
                    own_reservation.refund_amount = Decimal("0.00")
                    paid_amount = total
                own_reservation.status = "closed"
            else:
                account.balance = money(Decimal(account.balance) - total)
                paid_amount = total

    payment = Payment(
        session_id=session.id,
        user_id=session.user_id,
        amount=money(paid_amount),
        paid_at=ended_at,
    )
    db.add(payment)

    if charger.status != "offline":
        charger.status = "available"

    await db.flush()
    return payment
