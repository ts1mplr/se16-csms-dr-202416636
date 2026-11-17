from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.station import Connector
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.transaction import TransactionResponse
from app.schemas.user import TopUpRequest, UserResponse

router = APIRouter(prefix="/users", tags=["Users & Wallet"])


def _build_transaction_response(tx: Transaction) -> TransactionResponse:
    connector = tx.connector
    station = connector.station if connector else None
    return TransactionResponse(
        transaction_id=tx.transaction_id,
        user_id=tx.user_id,
        connector_id=tx.connector_id,
        start_time=tx.start_time,
        end_time=tx.end_time,
        energy_consumed=round(tx.energy_consumed, 4),
        total_cost=round(tx.total_cost, 2),
        station_id=station.station_id if station else None,
        station_name=station.station_name if station else None,
        location_name=station.location_name if station else None,
        price_per_kwh=connector.price_per_kwh if connector else None,
        is_active=tx.end_time is None,
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Xem thông tin tài khoản và số dư ví",
)
async def get_my_profile(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.post(
    "/me/topup",
    response_model=UserResponse,
    summary="Nạp tiền vào ví của người dùng hiện tại",
)
@router.post(
    "/topup",
    response_model=UserResponse,
    summary="Nạp tiền vào ví (alias)",
)
async def top_up_balance(
    payload: TopUpRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    current_user.balance = round(current_user.balance + payload.amount, 2)
    await db.commit()
    await db.refresh(current_user)
    return UserResponse.model_validate(current_user)


@router.get(
    "/me/transactions",
    response_model=list[TransactionResponse],
    summary="Lịch sử các phiên sạc của người dùng hiện tại",
)
async def get_my_transactions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TransactionResponse]:
    stmt = (
        select(Transaction)
        .options(selectinload(Transaction.connector).selectinload(Connector.station))
        .where(Transaction.user_id == current_user.user_id)
        .order_by(Transaction.start_time.desc())
    )
    result = await db.execute(stmt)
    transactions = result.scalars().all()
    return [_build_transaction_response(tx) for tx in transactions]


@router.get(
    "",
    response_model=list[UserResponse],
    summary="Danh sách toàn bộ người dùng",
)
async def list_users(
    db: AsyncSession = Depends(get_db),
) -> list[UserResponse]:
    result = await db.execute(select(User).order_by(User.user_id))
    users = result.scalars().all()
    return [UserResponse.model_validate(u) for u in users]


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Lấy thông tin người dùng theo ID",
)
async def get_user_by_id(
    user_id: int,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    result = await db.execute(select(User).where(User.user_id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy người dùng với ID {user_id}",
        )
    return UserResponse.model_validate(user)
