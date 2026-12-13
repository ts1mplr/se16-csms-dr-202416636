from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..repositories import UserRepository
from ..schemas import AuthResponse, ChangePasswordIn, LoginIn, RegisterIn, UserOut
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterIn, db: DbSession) -> AuthResponse:
    user_repo = UserRepository(db)
    if await user_repo.exists_by_username(payload.username):
        raise HTTPException(status.HTTP_409_CONFLICT, "Tên đăng nhập đã được sử dụng.")

    user = user_repo.create(
        username=payload.username,
        password_hash=hash_password(payload.password),
        is_admin=False,
    )
    try:
        await user_repo.commit()
    except IntegrityError:
        await user_repo.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Tên đăng nhập đã được sử dụng."
        ) from None

    await user_repo.refresh(user)
    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserOut.model_validate(user),
    )


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginIn, db: DbSession) -> AuthResponse:
    user = await UserRepository(db).get_by_username(payload.username)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Tên đăng nhập hoặc mật khẩu không đúng."
        )
    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserOut.model_validate(user),
    )


@router.get("/me", response_model=UserOut)
async def me(current_user: Annotated[User, Depends(get_current_user)]) -> UserOut:
    return UserOut.model_validate(current_user)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: ChangePasswordIn,
    db: DbSession,
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mật khẩu hiện tại không đúng.")
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Mật khẩu mới phải khác mật khẩu hiện tại."
        )
    user_repo = UserRepository(db)
    account = await user_repo.get_by_id(current_user.id, for_update=True)
    if account is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tài khoản.")
    account.password_hash = hash_password(payload.new_password)
    await user_repo.commit()
