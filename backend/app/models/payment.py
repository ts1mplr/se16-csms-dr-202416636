from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from ..db.session import Base


class Transaction(Base):
    """Signed wallet movement. Pending deposits from the gateway have no effect."""
    __tablename__ = "wallet_transactions"
    __table_args__ = (
        UniqueConstraint("kind", "session_id"),
        UniqueConstraint("kind", "reservation_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    session_id: Mapped[int | None] = mapped_column(ForeignKey("sessions.id"))
    reservation_id: Mapped[int | None] = mapped_column(ForeignKey("reservations.id"))
    external_ref: Mapped[str | None] = mapped_column(String(64), unique=True)
    kind: Mapped[str] = mapped_column(String(24))
    status: Mapped[str] = mapped_column(String(16), default="success")
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 0))
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
