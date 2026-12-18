from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, CheckConstraint, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column

from ..db.session import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("balance >= 0 AND bonus_seconds >= 0 AND paid_seconds BETWEEN 0 AND 17999", name="ck_users_balance_integer"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    bonus_seconds: Mapped[int] = mapped_column(BigInteger, server_default="0")
    paid_seconds: Mapped[int] = mapped_column(BigInteger, server_default="0")
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_admin: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 0), nullable=False, default=Decimal("0"), server_default=text("0")
    )
