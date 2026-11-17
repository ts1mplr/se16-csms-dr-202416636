from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status

from app.deps import DB, AdminUser, CurrentUser
from app.models import Transaction
from app.schemas import ActiveTransactionRead, TransactionRead, TransactionStart
from app.services import charging

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post("/start", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
async def start_charging(data: TransactionStart, current: CurrentUser, db: DB):
    return await charging.start_session(db, current.user_id, data.connector_id)


@router.post("/{transaction_id}/stop", response_model=TransactionRead)
async def stop_charging(transaction_id: int, current: CurrentUser, db: DB):
    return await charging.stop_session(db, transaction_id, current)


@router.get("/me", response_model=list[TransactionRead])
async def my_transactions(current: CurrentUser, db: DB, skip: int = 0, limit: int = 50):
    result = await db.scalars(
        charging.transactions_query()
        .where(Transaction.user_id == current.user_id)
        .order_by(Transaction.transaction_id.desc())
        .offset(max(skip, 0))
        .limit(min(max(limit, 1), 200))
    )
    return result.all()


@router.get("/me/active", response_model=ActiveTransactionRead | None)
async def my_active_transaction(current: CurrentUser, db: DB):
    tx = await charging.get_active_transaction(db, current.user_id)
    if tx is None:
        return None
    now = datetime.now(timezone.utc)
    energy, cost = charging.estimate(tx, now)
    data = ActiveTransactionRead.model_validate(tx)
    data.estimated_energy, data.estimated_cost, data.server_time = energy, cost, now
    return data


@router.get("", response_model=list[TransactionRead])
async def list_transactions(
    _: AdminUser,
    db: DB,
    user_id: int | None = None,
    connector_id: int | None = None,
    active: bool | None = None,
    skip: int = 0,
    limit: int = 100,
):
    stmt = charging.transactions_query().order_by(Transaction.transaction_id.desc())
    if user_id is not None:
        stmt = stmt.where(Transaction.user_id == user_id)
    if connector_id is not None:
        stmt = stmt.where(Transaction.connector_id == connector_id)
    if active is True:
        stmt = stmt.where(Transaction.end_time.is_(None))
    elif active is False:
        stmt = stmt.where(Transaction.end_time.is_not(None))
    result = await db.scalars(stmt.offset(max(skip, 0)).limit(min(max(limit, 1), 500)))
    return result.all()


@router.get("/{transaction_id}", response_model=TransactionRead)
async def get_transaction(transaction_id: int, current: CurrentUser, db: DB):
    tx = await charging.get_transaction(db, transaction_id)
    if tx is None or (tx.user_id != current.user_id and not current.is_admin):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy giao dịch")
    return tx
