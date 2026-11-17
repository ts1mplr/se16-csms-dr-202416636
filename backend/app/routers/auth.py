from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.redis import revoked_key
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.deps import DB, RedisDep, get_token_payload
from app.models import User
from app.schemas import Token, UserRead, UserRegister

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(data: UserRegister, db: DB):
    exists = await db.scalar(select(User.user_id).where(User.username == data.username))
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "Tên đăng nhập đã tồn tại")
    user = User(
        username=data.username,
        hashed_password=hash_password(data.password),
        balance=Decimal("0"),
        is_admin=False,
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Tên đăng nhập đã tồn tại")
    return user


@router.post("/login", response_model=Token)
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DB):
    user = await db.scalar(select(User).where(User.username == form.username))
    stored = user.hashed_password if user else DUMMY_HASH
    ok = verify_password(form.password, stored)
    if not user or not ok:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Sai tên đăng nhập hoặc mật khẩu",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token, expires_in = create_access_token(user.user_id)
    return Token(access_token=token, expires_in=expires_in)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(payload: Annotated[dict, Depends(get_token_payload)], redis: RedisDep):
    """Thu hồi token hiện tại (blacklist trong Redis tới khi token hết hạn)."""
    ttl = int(payload["exp"] - datetime.now(timezone.utc).timestamp())
    if ttl > 0:
        await redis.set(revoked_key(payload["jti"]), "1", ex=ttl)
