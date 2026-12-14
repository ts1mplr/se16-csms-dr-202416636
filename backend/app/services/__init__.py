"""Lớp nghiệp vụ (service layer) — hàm module thuần FastAPI.

Mỗi hàm nhận ``AsyncSession`` ở tham số đầu và gọi trực tiếp các hàm truy vấn
trong ``app.db.queries``. Không có class bean / constructor injection như Spring:
FastAPI truyền session qua ``Depends(get_db)`` ở tầng router.
"""

from . import reservation_service, session_service, station_service

__all__ = ["reservation_service", "session_service", "station_service"]
