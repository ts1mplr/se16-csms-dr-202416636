"""Kết nối PostgreSQL (SQLAlchemy async) và dependency ``get_db`` của FastAPI.

Đây là toàn bộ "tầng truy cập dữ liệu" hạ tầng: engine, session factory và
dependency cấp ``AsyncSession`` theo request. Không có lớp Repository dạng
Spring (``JpaRepository``): các truy vấn cụ thể nằm trong ``app.db.queries``.
"""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from ..core.config import settings


class Base(DeclarativeBase):
    """Base khai báo ORM cho toàn bộ model."""


engine = create_async_engine(settings.database_url, echo=False, pool_pre_ping=True)

AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def get_db() -> AsyncIterator[AsyncSession]:
    """Dependency chuẩn của FastAPI: một ``AsyncSession`` cho mỗi request.

    Session không tự commit; service/handler gọi ``transaction(db)`` để chốt một
    đơn vị công việc (unit of work) rõ ràng.
    """
    async with AsyncSessionLocal() as session:
        yield session


async def create_all() -> None:
    """Tạo bảng theo metadata (tiện cho dev; production dùng Alembic)."""
    # Import để SQLAlchemy đăng ký toàn bộ model trước khi tạo bảng.
    from .. import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS btree_gist")
        await conn.run_sync(Base.metadata.create_all)


__all__ = ["Base", "AsyncSessionLocal", "create_all", "engine", "get_db"]
