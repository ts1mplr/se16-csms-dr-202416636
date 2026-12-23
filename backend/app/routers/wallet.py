"""UC06. Only a verified gateway result can credit a top-up."""
import hmac
from uuid import uuid4
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..core.config import settings
from ..db import queries, transaction
from ..deps import CurrentUser, DbSession
from ..schemas import PaymentOut, TopUpIn
from ..services.ticker import synchronize

router = APIRouter(prefix="/api/wallet", tags=["wallet"])
rewards = APIRouter(prefix="/api/rewards", tags=["rewards"])


def sign(message):
    return hmac.digest(settings.gateway_secret.encode(), message.encode(), "sha256").hex()


class Result(TopUpIn):
    reference: str
    status: Literal["success", "failed", "cancelled"]
    signature: str


@router.post("/topup")
async def top_up(payload: TopUpIn, db: DbSession, current_user: CurrentUser):
    reference = uuid4().hex
    async with transaction(db):
        queries.payments.record(db, current_user, "topup", payload.amount,
                                status="pending", external_ref=reference)
    signature = sign(f"{reference}:{payload.amount}")
    return {"reference": reference, "status": "pending",
            "url": f"{settings.gateway_url}/pay/{reference}/{payload.amount}/{signature}"}


@router.post("/webhook")
async def webhook(payload: Result, db: DbSession):
    expected = sign(f"{payload.reference}:{payload.amount}:{payload.status}")
    if not hmac.compare_digest(expected.encode(), payload.signature.encode()):
        raise HTTPException(403, "Chữ ký không hợp lệ.")
    async with transaction(db):
        await synchronize(db)
        order = await queries.payments.lookup(db, payload.reference)
        if not order or order.amount != payload.amount:
            raise HTTPException(409, "Lệnh nạp không khớp.")
        if order.status == "pending":
            if payload.status == "success":
                user = await queries.users.get_user(db, order.user_id, for_update=True)
                user.balance += order.amount
            order.status = payload.status
        return {"status": order.status}


@rewards.get("/me")
async def reward_balance(current_user: CurrentUser):
    return {"bonus_seconds": current_user.bonus_seconds, "paid_seconds": current_user.paid_seconds}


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
