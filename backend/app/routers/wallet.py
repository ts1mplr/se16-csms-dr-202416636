"""Router ví giả lập: nạp tiền và lịch sử thanh toán (UC-01)."""

from decimal import Decimal

from fastapi import APIRouter, HTTPException, status

from ..db import queries, transaction
from ..deps import CurrentUser, DbSession
from ..schemas import PaymentOut, TopUpIn, UserOut
from ..services.pricing import money

router = APIRouter(prefix="/api/wallet", tags=["wallet"])


@router.post("/topup", response_model=UserOut)
async def top_up(payload: TopUpIn, db: DbSession, current_user: CurrentUser) -> UserOut:
    account = await queries.users.get_user(db, current_user.id, for_update=True)
    if account is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tài khoản.")

    async with transaction(db):
        account.balance = money(Decimal(account.balance) + payload.amount)

    await db.refresh(account)
    return UserOut.model_validate(account)


@router.get("/payments", response_model=list[PaymentOut])
async def my_payments(db: DbSession, current_user: CurrentUser) -> list[PaymentOut]:
    rows = await queries.payments.list_user_payments_with_details(
        db, current_user.id
    )
    return [
        PaymentOut.model_validate(payment).model_copy(
            update={"charger_code": code, "station_address": address}
        )
        for payment, code, address in rows
    ]
