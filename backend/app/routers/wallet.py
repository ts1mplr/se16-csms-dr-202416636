from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import get_current_user
from ..models import Charger, ChargingSession, Payment, Station, User
from ..schemas import PaymentOut, TopUpIn, UserOut
from ..services.pricing import money

router = APIRouter(prefix="/api/wallet", tags=["wallet"])

DbSession = Annotated[AsyncSession, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/topup", response_model=UserOut)
async def top_up(payload: TopUpIn, db: DbSession, current_user: CurrentUser) -> UserOut:
    account = await db.get(User, current_user.id, with_for_update=True)
    if account is None:
        # Không thể xảy ra trong luồng bình thường, phòng khi tài khoản bị xoá.
        from fastapi import HTTPException, status

        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tài khoản.")

    account.balance = money(Decimal(account.balance) + payload.amount)
    await db.commit()
    await db.refresh(account)
    return UserOut.model_validate(account)


@router.get("/payments", response_model=list[PaymentOut])
async def my_payments(db: DbSession, current_user: CurrentUser) -> list[PaymentOut]:
    rows = (
        await db.execute(
            select(Payment, Charger.code, Station.address)
            .join(ChargingSession, ChargingSession.id == Payment.session_id)
            .join(Charger, Charger.id == ChargingSession.charger_id)
            .join(Station, Station.id == Charger.station_id)
            .where(Payment.user_id == current_user.id)
            .order_by(Payment.paid_at.desc().nulls_last(), Payment.id.desc())
        )
    ).all()
    return [
        PaymentOut.model_validate(payment).model_copy(
            update={"charger_code": code, "station_address": address}
        )
        for payment, code, address in rows
    ]
