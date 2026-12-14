"""Nền tảng dùng chung của lớp FastAPI thuần (core).

Chứa cấu hình, đối tượng kết nối cơ sở dữ liệu và các hàm tiện ích không phụ thuộc
nghiệp vụ. Mọi module khác chỉ import từ đây hoặc từ ``app.db`` / ``app.services``.
"""

from .config import Settings, get_settings, settings

__all__ = ["Settings", "get_settings", "settings"]
