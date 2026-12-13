from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models import Reservation, User
from ..repositories import ChargerRepository, ReservationRepository, UserRepository
from . import lookups
from .pricing import compute_amount, ensure_utc, money


async def create_reservation(
    db: AsyncSession,
    user: User,
    charger_id: int,
    start_time: datetime,
    end_time: datetime,
) -> tuple[Reservation, Decimal]:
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

    charger_repo = ChargerRepository(db)
    reservation_repo = ReservationRepository(db)
    user_repo = UserRepository(db)

    charger = await charger_repo.get_by_id(charger_id, for_update=True)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")
    if charger.status == "offline":
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Trụ sạc đang bảo trì, không thể đặt trước."
        )

    if await reservation_repo.has_overlap(charger_id, start, end):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Khung giờ này đã có người đặt trước trên trụ sạc.",
        )

    price = await lookups.get_price_per_hour(db, charger)
    deposit = compute_amount(start, end, price)

    locked_user = await user_repo.get_by_id(user.id, for_update=True)
    if locked_user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Không tìm thấy tài khoản.")
    if Decimal(locked_user.balance) < deposit:
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED,
            f"Số dư không đủ để đặt cọc. Cần {deposit:,.2f} ₫, hiện có {Decimal(locked_user.balance):,.2f} ₫.",
        )

    locked_user.balance = money(Decimal(locked_user.balance) - deposit)
    reservation = reservation_repo.create(
        user_id=locked_user.id,
        charger_id=charger_id,
        start_time=start,
        end_time=end,
        deposit_amount=deposit,
    )
    await reservation_repo.commit()
    await reservation_repo.refresh(reservation)
    return reservation, Decimal(locked_user.balance)


async def cancel_reservation(
    db: AsyncSession, user: User, reservation_id: int
) -> tuple[Reservation, Decimal]:
    charger_repo = ChargerRepository(db)
    reservation_repo = ReservationRepository(db)
    user_repo = UserRepository(db)

    preview = await reservation_repo.get_by_id(reservation_id)
    if preview is None or preview.user_id != user.id:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Không tìm thấy lịch đặt của bạn."
        )

    charger = await charger_repo.get_by_id(preview.charger_id, for_update=True)
    reservation = await reservation_repo.get_by_id(reservation_id, for_update=True)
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
    refund = deposit if remaining_seconds >= 3600 else money(deposit * Decimal("0.5"))

    locked_user = await user_repo.get_by_id(reservation.user_id, for_update=True)
    if locked_user is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Không tìm thấy tài khoản đặt lịch."
        )
    locked_user.balance = money(Decimal(locked_user.balance) + refund)

    reservation.refund_amount = refund
    reservation.status = "closed"

    if charger is not None:
        from .charger_service import reconcile_charger

        await reconcile_charger(db, charger)

    await reservation_repo.commit()
    await reservation_repo.refresh(reservation)
    return reservation, Decimal(locked_user.balance)
