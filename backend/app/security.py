import hashlib
import hmac
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from pwdlib import PasswordHash

from .config import settings

_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hash.verify(password, password_hash)
    except Exception:  # hash hỏng hoặc sai định dạng
        return False


def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": str(user_id), "exp": expire, "type": "access"}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    """Raise jose.JWTError nếu token không hợp lệ/hết hạn."""
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


def _timestamp_token(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).strftime("%Y%m%d%H%M%S%f")


def make_guest_token(session_id: int, start_time: datetime) -> str:
    """Token stateless cho khách vãng lai, không cần thêm cột trong database."""
    message = f"{session_id}:{_timestamp_token(start_time)}".encode()
    return hmac.new(settings.jwt_secret.encode(), message, hashlib.sha256).hexdigest()


def verify_guest_token(session_id: int, start_time: datetime, token: str | None) -> bool:
    if not token:
        return False
    return hmac.compare_digest(make_guest_token(session_id, start_time), token)


__all__ = [
    "JWTError",
    "create_access_token",
    "decode_token",
    "hash_password",
    "make_guest_token",
    "verify_guest_token",
    "verify_password",
]
