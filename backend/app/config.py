"""Cấu hình ứng dụng — giữ đường dẫn cũ ``app.config`` cho tương thích.

Cài đặt thực tế nằm ở :mod:`app.core.config`.
"""

from .core.config import Settings, get_settings, settings

__all__ = ["Settings", "get_settings", "settings"]
