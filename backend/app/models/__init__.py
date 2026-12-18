"""SQLAlchemy ORM models cho 6 bảng CSMS.

Models thuần quan hệ (không ActiveRecord): chỉ mô tả bảng/cột, không chứa logic
truy vấn hay khởi tạo thực thể phức tạp. Mọi truy vấn nằm ở ``app.db.queries``.
"""

from .charger import Charger
from .payment import Transaction
from .reservation import Reservation
from .session import ChargingSession
from .station import Station
from .user import User

__all__ = ["Charger", "ChargingSession", "Transaction", "Reservation", "Station", "User"]
