from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.deps import DB, AdminUser, CurrentUser
from app.models import User
from app.schemas import TopUp, UserAdminUpdate, UserRead

router = APIRouter(prefix="/users", tags=["Users"])


async def _locked_user(db, user_id: int) -> User:
    user = await db.scalar(
        select(User)
        .where(User.user_id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy người dùng")
    return user


@router.get("/me", response_model=UserRead)
async def read_me(user: CurrentUser):
    return user


@router.post("/me/topup", response_model=UserRead)
async def topup_me(data: TopUp, user: CurrentUser, db: DB):
    """Nạp tiền vào ví (mô phỏng)."""
    locked = await _locked_user(db, user.user_id)
    locked.balance += data.amount
    await db.commit()
    return locked


@router.get("", response_model=list[UserRead])
async def list_users(_: AdminUser, db: DB, skip: int = 0, limit: int = 100):
    result = await db.scalars(
        select(User).order_by(User.user_id).offset(max(skip, 0)).limit(min(max(limit, 1), 500))
    )
    return result.all()


@router.post("/{user_id}/topup", response_model=UserRead)
async def topup_user(user_id: int, data: TopUp, _: AdminUser, db: DB):
    locked = await _locked_user(db, user_id)
    locked.balance += data.amount
    await db.commit()
    return locked


@router.patch("/{user_id}", response_model=UserRead)
async def update_user(user_id: int, data: UserAdminUpdate, admin: AdminUser, db: DB):
    if user_id == admin.user_id and not data.is_admin:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Không thể tự gỡ quyền admin của chính mình")
    locked = await _locked_user(db, user_id)
    locked.is_admin = data.is_admin
    await db.commit()
    return locked
