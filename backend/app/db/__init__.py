"""Lớp truy cập dữ liệu (data access) của CSMS.

Không dùng Repository Pattern kiểu Spring (``interface XRepository extends
JpaRepository`` + ``@Component`` bean). Thay vào đó là các **hàm module**
nhận ``AsyncSession`` — cách viết FastAPI/SQLAlchemy thuần, dễ test bằng
``AsyncSession`` giả hoặc Mock, không cần container DI.

- ``app.db.queries.{users,stations,chargers,reservations,sessions,payments}``:
  câu truy vấn cụ thể theo bảng.
- ``app.db.transaction``: quản lý commit/rollback (thay ``@Transactional``).
"""

from .session import AsyncSessionLocal, Base, create_all, engine, get_db
from .transaction import transaction

__all__ = [
    "Base",
    "AsyncSessionLocal",
    "create_all",
    "engine",
    "get_db",
    "transaction",
]
