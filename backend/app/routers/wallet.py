from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..repositories import PaymentRepository, UserRepository
from ..schemas import PaymentOut, TopUpIn, UserOut
from ..services.pricing import money

router = APIRouter(prefix="/api/wallet", tags=["wallet"])

DbSession = Annotated[AsyncSession, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/topup", response_model=UserOut)
async def top_up(payload: TopUpIn, db: DbSession, current_user: CurrentUser) -> UserOut:
    user_repo = UserRepository(db)
    account = await user_repo.get_by_id(current_user.id, for_update=True)
    if account is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tài khoản.")

    account.balance = money(Decimal(account.balance) + payload.amount)
    await user_repo.commit()
    await user_repo.refresh(account)
    return UserOut.model_validate(account)


@router.get("/payments", response_model=list[PaymentOut])
async def my_payments(db: DbSession, current_user: CurrentUser) -> list[PaymentOut]:
    rows = await PaymentRepository(db).list_by_user_with_details(current_user.id)
    return [
        PaymentOut.model_validate(payment).model_copy(
            update={"charger_code": code, "station_address": address}
        )
        for payment, code, address in rows
    ]
