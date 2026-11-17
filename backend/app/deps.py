from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.redis import get_redis, revoked_key
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_PREFIX}/auth/login")

DB = Annotated[AsyncSession, Depends(get_db)]
RedisDep = Annotated[Redis, Depends(get_redis)]

_credentials_error = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Token không hợp lệ hoặc đã hết hạn",
    headers={"WWW-Authenticate": "Bearer"},
)


async def get_token_payload(
    token: Annotated[str, Depends(oauth2_scheme)], redis: RedisDep
) -> dict:
    try:
        payload = decode_access_token(token)
    except jwt.PyJWTError:
        raise _credentials_error
    try:
        if await redis.exists(revoked_key(payload["jti"])):
            raise _credentials_error
    except RedisError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Redis không khả dụng")
    return payload


async def get_current_user(
    payload: Annotated[dict, Depends(get_token_payload)], db: DB
) -> User:
    try:
        user_id = int(payload["sub"])
    except ValueError:
        raise _credentials_error
    user = await db.get(User, user_id)
    if user is None:
        raise _credentials_error
    return user


async def get_admin_user(user: Annotated[User, Depends(get_current_user)]) -> User:
    if not user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Yêu cầu quyền quản trị viên")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(get_admin_user)]
