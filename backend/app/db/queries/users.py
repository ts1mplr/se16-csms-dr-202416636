"""Truy vấn bảng ``users``."""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import User


async def get_user(
    db: AsyncSession, user_id: int, *, for_update: bool = False
) -> User | None:
    return await db.get(User, user_id, with_for_update=for_update)


async def get_user_by_username(db: AsyncSession, username: str) -> User | None:
    return await db.scalar(select(User).where(User.username == username))


async def username_exists(db: AsyncSession, username: str) -> bool:
    found = await db.scalar(select(User.id).where(User.username == username).limit(1))
    return found is not None


async def create_user(
    db: AsyncSession,
    username: str,
    password_hash: str,
    *,
    is_admin: bool = False,
    balance: Decimal = Decimal("0"),
) -> User:
    user = User(
        username=username,
        password_hash=password_hash,
        is_admin=is_admin,
        balance=balance,
    )
    db.add(user)
    return user


async def add_balance(db: AsyncSession, user: User, amount: Decimal) -> User:
    """Cộng (hoặc trừ nếu âm) số dư ví; giá trị đã được chuẩn hoá bởi caller."""
    user.balance += amount
    return user


async def count_users(db: AsyncSession) -> int:
    return await db.scalar(select(func.count()).select_from(User)) or 0


__all__ = [
    "add_balance",
    "count_users",
    "create_user",
    "get_user",
    "get_user_by_username",
    "username_exists",
]
