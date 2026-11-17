import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    Numeric,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class ConnectorStatus(str, enum.Enum):
    AVAILABLE = "Available"
    CHARGING = "Charging"
    MAINTENANCE = "Maintenance"


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    balance: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)


class ChargingStation(Base):
    __tablename__ = "charging_stations"

    station_id: Mapped[int] = mapped_column(primary_key=True)
    station_name: Mapped[str] = mapped_column(String(150))
    location_name: Mapped[str] = mapped_column(String(255))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)

    connectors: Mapped[list["Connector"]] = relationship(
        back_populates="station",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="Connector.connector_id",
    )


class Connector(Base):
    __tablename__ = "connectors"

    connector_id: Mapped[int] = mapped_column(primary_key=True)
    station_id: Mapped[int] = mapped_column(
        ForeignKey("charging_stations.station_id", ondelete="CASCADE"), index=True
    )
    status: Mapped[ConnectorStatus] = mapped_column(
        SAEnum(
            ConnectorStatus,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        ),
        default=ConnectorStatus.AVAILABLE,
    )
    price_per_kwh: Mapped[Decimal] = mapped_column(Numeric(10, 2))

    station: Mapped[ChargingStation] = relationship(back_populates="connectors")


class Transaction(Base):
    __tablename__ = "transactions"

    transaction_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), index=True)
    connector_id: Mapped[int] = mapped_column(
        ForeignKey("connectors.connector_id"), index=True
    )
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    energy_consumed: Mapped[Decimal | None] = mapped_column(Numeric(10, 3), nullable=True)
    total_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)

    user: Mapped[User] = relationship()
    connector: Mapped[Connector] = relationship()

    # Các thuộc tính dẫn xuất dùng cho response; cần load sẵn user/connector/station
    # (xem app.services.charging.TX_LOAD) vì async không lazy-load được.
    @property
    def username(self) -> str:
        return self.user.username

    @property
    def station_id(self) -> int:
        return self.connector.station_id

    @property
    def station_name(self) -> str:
        return self.connector.station.station_name

    @property
    def price_per_kwh(self) -> Decimal:
        return self.connector.price_per_kwh

    __table_args__ = (
        # Mỗi súng / mỗi user chỉ có tối đa 1 phiên sạc đang chạy (end_time IS NULL)
        Index(
            "uq_active_tx_connector",
            "connector_id",
            unique=True,
            postgresql_where=text("end_time IS NULL"),
            sqlite_where=text("end_time IS NULL"),
        ),
        Index(
            "uq_active_tx_user",
            "user_id",
            unique=True,
            postgresql_where=text("end_time IS NULL"),
            sqlite_where=text("end_time IS NULL"),
        ),
    )
