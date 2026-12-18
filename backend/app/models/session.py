from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column

from ..db.session import Base


class ChargingSession(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    charger_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("chargers.id"), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    refund_amount: Mapped[Decimal] = mapped_column(Numeric(14, 0), default=0, server_default=text("0"))
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00"), server_default=text("0.00")
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="charging", server_default=text("'charging'")
    )

    reservation_id: Mapped[int | None] = mapped_column(ForeignKey("reservations.id"), unique=True)
    price_per_hour: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    paid_seconds: Mapped[int] = mapped_column(BigInteger, server_default="0")
    used_bonus: Mapped[int] = mapped_column(BigInteger, server_default="0")
    earned_bonus: Mapped[int] = mapped_column(BigInteger, server_default="0")
    reason: Mapped[str | None] = mapped_column(String(24))

    __table_args__ = (
        Index("one_active_user", "user_id", unique=True, postgresql_where=text("status='charging'")),
        Index("one_active_charger", "charger_id", unique=True, postgresql_where=text("status='charging'")),
    )
