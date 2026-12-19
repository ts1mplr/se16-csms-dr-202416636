"""Kết nối PostgreSQL (SQLAlchemy async) và dependency ``get_db`` của FastAPI.

Engine và session factory dùng chung trong tiến trình. Dependency tạo
``AsyncSession`` cho từng request. Các truy vấn nằm trong ``app.db.queries``.
"""

from collections.abc import AsyncIterator

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection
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


class IncompatibleSchemaError(RuntimeError):
    """Database tables do not match the active CSMS schema."""


def validate_schema(conn: Connection) -> None:
    """Check existing tables before creating or accessing any CSMS data."""
    inspector = inspect(conn)
    schema = conn.scalar(text("SELECT current_schema()"))
    existing = set(inspector.get_table_names(schema=schema))
    expected = {table.name: table for table in Base.metadata.tables.values()}
    if existing.isdisjoint(expected):
        return

    problems = []
    for name, table in sorted(expected.items()):
        if name not in existing:
            problems.append(f"missing table {name}")
            continue
        columns = {column["name"]: column for column in inspector.get_columns(name, schema=schema)}
        for column in table.columns:
            if column.name not in columns:
                problems.append(f"missing column {name}.{column.name}")
            elif not column.nullable and columns[column.name]["nullable"]:
                problems.append(f"{name}.{column.name} permits NULL")

    if problems:
        raise IncompatibleSchemaError(
            "Database schema is incompatible with CSMS: "
            + "; ".join(problems)
            + ". Use a new database or configure a compatible CSMS_DB_VOLUME. "
            "Preserve existing data before migrating."
        )


async def create_all() -> None:
    """Tạo bảng theo metadata (tiện cho dev; production dùng Alembic)."""
    # Import để SQLAlchemy đăng ký toàn bộ model trước khi tạo bảng.
    from .. import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(validate_schema)
        await conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS btree_gist")
        await conn.run_sync(Base.metadata.create_all)


__all__ = ["Base", "AsyncSessionLocal", "create_all", "engine", "get_db"]
