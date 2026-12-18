from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column

from sqlalchemy import CheckConstraint, func
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from ..db.session import Base


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    charger_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("chargers.id"), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    price_per_hour: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    deposit_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00"), server_default=text("0.00")
    )
    refund_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00"), server_default=text("0.00")
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="booked", server_default=text("'booked'")
    )

    __table_args__ = (
        CheckConstraint("start_time < end_time AND price_per_hour > 0"),
        ExcludeConstraint((charger_id, "="), (func.tstzrange(start_time, end_time), "&&"),
                          where=text("status = 'booked'"), name="distinct_charger_slots"),
        ExcludeConstraint((user_id, "="), (func.tstzrange(start_time, end_time), "&&"),
                          where=text("status = 'booked'"), name="distinct_user_slots"),
        Index("idx_res_charger_status_time", "charger_id", "status", "start_time"),
    )
