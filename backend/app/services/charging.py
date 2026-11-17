"""Nghiệp vụ phiên sạc: bắt đầu, kết thúc, tính điện năng / chi phí."""

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models import Connector, ConnectorStatus, Transaction, User

# Load sẵn các quan hệ cần cho TransactionRead
TX_LOAD = (
    selectinload(Transaction.user),
    selectinload(Transaction.connector).selectinload(Connector.station),
)


def aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _lock(stmt: Select) -> Select:
    return stmt.with_for_update().execution_options(populate_existing=True)


def calc_energy(start: datetime, end: datetime) -> Decimal:
    """Điện năng mô phỏng (kWh) = công suất × thời gian × hệ số tăng tốc."""
    seconds = max((aware(end) - aware(start)).total_seconds(), 0.0)
    kwh = settings.CHARGER_POWER_KW * seconds * settings.SIMULATION_SPEED / 3600
    return Decimal(str(kwh)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def calc_cost(energy: Decimal, price_per_kwh: Decimal) -> Decimal:
    return (energy * price_per_kwh).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def estimate(tx: Transaction, now: datetime | None = None) -> tuple[Decimal, Decimal]:
    energy = calc_energy(tx.start_time, now or datetime.now(timezone.utc))
    return energy, calc_cost(energy, tx.price_per_kwh)


def transactions_query() -> Select:
    return select(Transaction).options(*TX_LOAD)


async def get_transaction(db: AsyncSession, transaction_id: int) -> Transaction | None:
    return await db.scalar(
        transactions_query()
        .where(Transaction.transaction_id == transaction_id)
        .execution_options(populate_existing=True)
    )


async def get_active_transaction(db: AsyncSession, user_id: int) -> Transaction | None:
    return await db.scalar(
        transactions_query().where(Transaction.user_id == user_id, Transaction.end_time.is_(None))
    )


async def start_session(db: AsyncSession, user_id: int, connector_id: int) -> Transaction:
    # Thứ tự khoá cố định: user -> connector (tránh deadlock)
    user = await db.scalar(_lock(select(User).where(User.user_id == user_id)))
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy người dùng")

    if await get_active_transaction(db, user_id) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Bạn đang có một phiên sạc chưa kết thúc")
    if user.balance <= 0:
        raise HTTPException(status.HTTP_402_PAYMENT_REQUIRED, "Số dư không đủ, vui lòng nạp tiền")

    connector = await db.scalar(_lock(select(Connector).where(Connector.connector_id == connector_id)))
    if connector is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy súng sạc")
    if connector.status != ConnectorStatus.AVAILABLE:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Súng sạc không sẵn sàng (trạng thái: {connector.status.value})",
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
    return await get_transaction(db, tx.transaction_id)  # type: ignore[return-value]


async def stop_session(db: AsyncSession, transaction_id: int, actor: User) -> Transaction:
    tx = await db.scalar(_lock(select(Transaction).where(Transaction.transaction_id == transaction_id)))
    if tx is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy giao dịch")
    if tx.user_id != actor.user_id and not actor.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Không có quyền với giao dịch này")
    if tx.end_time is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Phiên sạc đã kết thúc")

    owner = await db.scalar(_lock(select(User).where(User.user_id == tx.user_id)))
    connector = await db.scalar(_lock(select(Connector).where(Connector.connector_id == tx.connector_id)))

    end = datetime.now(timezone.utc)
    energy = calc_energy(tx.start_time, end)
    cost = calc_cost(energy, connector.price_per_kwh)

    tx.end_time = end
    tx.energy_consumed = energy
    tx.total_cost = cost
    owner.balance -= cost  # có thể âm nhẹ nếu sạc quá số dư; khi đó không thể bắt đầu phiên mới
    connector.status = ConnectorStatus.AVAILABLE
    await db.commit()
    return await get_transaction(db, transaction_id)  # type: ignore[return-value]
