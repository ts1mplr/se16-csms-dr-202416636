from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.deps import DB, AdminUser, CurrentUser
from app.models import Connector, ConnectorStatus, Transaction, User
from app.schemas import TransactionRead, TransactionStart

router = APIRouter(prefix="/transactions", tags=["Transactions"])


def _lock(stmt):
    return stmt.with_for_update().execution_options(populate_existing=True)


def _calc_energy(start: datetime, end: datetime) -> Decimal:
    """Điện năng mô phỏng (kWh) = công suất * thời gian sạc * hệ số tăng tốc."""
    seconds = max((end - start).total_seconds(), 0.0)
    kwh = settings.CHARGER_POWER_KW * seconds * settings.SIMULATION_SPEED / 3600
    return Decimal(str(kwh)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


@router.post("/start", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
async def start_charging(data: TransactionStart, current: CurrentUser, db: DB):
    # Khoá user rồi tới connector (thứ tự cố định để tránh deadlock)
    user = await db.scalar(_lock(select(User).where(User.user_id == current.user_id)))

    active = await db.scalar(
        select(Transaction.transaction_id).where(
            Transaction.user_id == user.user_id, Transaction.end_time.is_(None)
        )
    )
    if active is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Bạn đang có một phiên sạc chưa kết thúc")
    if user.balance <= 0:
        raise HTTPException(status.HTTP_402_PAYMENT_REQUIRED, "Số dư không đủ, vui lòng nạp tiền")

    connector = await db.scalar(
        _lock(select(Connector).where(Connector.connector_id == data.connector_id))
    )
    if connector is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy súng sạc")
    if connector.status != ConnectorStatus.AVAILABLE:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Súng sạc không sẵn sàng (trạng thái: {connector.status.value})"
        )

    connector.status = ConnectorStatus.CHARGING
    tx = Transaction(
        user_id=user.user_id,
        connector_id=connector.connector_id,
        start_time=datetime.now(timezone.utc),
    )
    db.add(tx)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Súng sạc hoặc người dùng đang có phiên sạc")
    return tx


@router.post("/{transaction_id}/stop", response_model=TransactionRead)
async def stop_charging(transaction_id: int, current: CurrentUser, db: DB):
    tx = await db.scalar(_lock(select(Transaction).where(Transaction.transaction_id == transaction_id)))
    if tx is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy giao dịch")
    if tx.user_id != current.user_id and not current.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Không có quyền với giao dịch này")
    if tx.end_time is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Phiên sạc đã kết thúc")

    owner = await db.scalar(_lock(select(User).where(User.user_id == tx.user_id)))
    connector = await db.scalar(
        _lock(select(Connector).where(Connector.connector_id == tx.connector_id))
    )

    end = datetime.now(timezone.utc)
    start = tx.start_time if tx.start_time.tzinfo else tx.start_time.replace(tzinfo=timezone.utc)
    energy = _calc_energy(start, end)
    cost = (energy * connector.price_per_kwh).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    tx.end_time = end
    tx.energy_consumed = energy
    tx.total_cost = cost
    owner.balance -= cost  # có thể âm nhẹ nếu sạc quá số dư; khi đó không thể bắt đầu phiên mới
    connector.status = ConnectorStatus.AVAILABLE
    await db.commit()
    return tx


@router.get("/me", response_model=list[TransactionRead])
async def my_transactions(current: CurrentUser, db: DB, skip: int = 0, limit: int = 50):
    result = await db.scalars(
        select(Transaction)
        .where(Transaction.user_id == current.user_id)
        .order_by(Transaction.transaction_id.desc())
        .offset(max(skip, 0))
        .limit(min(max(limit, 1), 200))
    )
    return result.all()


@router.get("/me/active", response_model=TransactionRead | None)
async def my_active_transaction(current: CurrentUser, db: DB):
    return await db.scalar(
        select(Transaction).where(
            Transaction.user_id == current.user_id, Transaction.end_time.is_(None)
        )
    )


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
    stmt = select(Transaction).order_by(Transaction.transaction_id.desc())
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
    tx = await db.get(Transaction, transaction_id)
    if tx is None or (tx.user_id != current.user_id and not current.is_admin):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy giao dịch")
    return tx
