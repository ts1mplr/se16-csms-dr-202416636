"""Bọc một session trong transaction; khôi phục dữ liệu sau khi rollback.

**Vấn đề:** ``AsyncSession.rollback()`` chỉ hủy thay đổi ở tầng database — các ORM entity
đang gắn với session vẫn mang giá trị mới trong bộ nhớ (``expire_on_commit=False`` khiến
SQLAlchemy không tự làm mới). Nếu lỗi xảy ra giữa chừng (ví dụ: commit vi phạm ràng buộc
``UNIQUE``), các entity đã bị sửa vẫn giữ giá trị sai cho tới khi session bị đóng.

Hàm ``transaction`` dưới đây gọi ``expire_all()`` trước khi rollback để buộc session nạp lại
dữ liệu từ database — cách xử lý tường minh của FastAPI/SQLAlchemy, không cần AOP như
``@Transactional`` của Spring.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession


@asynccontextmanager
async def transaction(db: AsyncSession) -> AsyncIterator[AsyncSession]:
    """Bọc một khối thao tác ghi trong đúng một transaction.

    Commit khi khối lệnh kết thúc bình thường; ``expire_all()`` + rollback khi có exception
    để caller nhận lại dữ liệu sạch từ database.
    """
    try:
        yield db
        await db.commit()
    except Exception:
        db.expire_all()
        await db.rollback()
        raise


__all__ = ["transaction"]
