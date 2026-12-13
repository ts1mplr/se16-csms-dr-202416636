from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import User
from .base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Truy xuất và thao tác dữ liệu bảng ``users``."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db, User)

    async def get_by_username(self, username: str) -> User | None:
        return await self.db.scalar(select(User).where(User.username == username))

    async def exists_by_username(self, username: str) -> bool:
        user_id = await self.db.scalar(
            select(User.id).where(User.username == username).limit(1)
        )
        return user_id is not None

    def create(
        self,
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
        return self.add(user)
