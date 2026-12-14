"""Khởi tạo bảng theo metadata SQLAlchemy (tiện cho dev)."""

from .database import Base, create_all

__all__ = ["Base", "create_all"]
