"""Router xác thực & tài khoản: đăng ký, đăng nhập, đổi mật khẩu (UC-01)."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError

from ..db import queries, transaction
from ..deps import CurrentUser, DbSession
from ..schemas import AuthResponse, ChangePasswordIn, LoginIn, RegisterIn, UserOut
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED
)
async def register(payload: RegisterIn, db: DbSession) -> AuthResponse:
    if await queries.users.username_exists(db, payload.username):
        raise HTTPException(status.HTTP_409_CONFLICT, "Tên đăng nhập đã được sử dụng.")

    try:
        async with transaction(db):
            user = await queries.users.create_user(
                db,
                username=payload.username,
                password_hash=hash_password(payload.password),
                is_admin=False,
            )
    except IntegrityError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Tên đăng nhập đã được sử dụng."
        ) from None

    await db.refresh(user)
    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserOut.model_validate(user),
    )


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginIn, db: DbSession) -> AuthResponse:
    user = await queries.users.get_user_by_username(db, payload.username)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Tên đăng nhập hoặc mật khẩu không đúng."
        )
    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserOut.model_validate(user),
    )


@router.get("/me", response_model=UserOut)
async def me(current_user: CurrentUser) -> UserOut:
    return UserOut.model_validate(current_user)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: ChangePasswordIn, db: DbSession, current_user: CurrentUser
) -> None:
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mật khẩu hiện tại không đúng.")
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Mật khẩu mới phải khác mật khẩu hiện tại."
        )

    account = await queries.users.get_user(db, current_user.id, for_update=True)
    if account is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tài khoản.")

    async with transaction(db):
        account.password_hash = hash_password(payload.new_password)
