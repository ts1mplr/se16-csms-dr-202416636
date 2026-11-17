import enum
from typing import TYPE_CHECKING
from sqlalchemy import Enum as SQLEnum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.transaction import Transaction


class ConnectorStatus(str, enum.Enum):
    AVAILABLE = "Available"
    CHARGING = "Charging"
    MAINTENANCE = "Maintenance"


class ChargingStation(Base):
    __tablename__ = "charging_stations"

    station_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    station_name: Mapped[str] = mapped_column(String(255), nullable=False)
    location_name: Mapped[str] = mapped_column(String(500), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    connectors: Mapped[list["Connector"]] = relationship(
        "Connector",
        back_populates="station",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="Connector.connector_id",
    )


class Connector(Base):
    __tablename__ = "connectors"

    connector_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    station_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("charging_stations.station_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[ConnectorStatus] = mapped_column(
        SQLEnum(
            ConnectorStatus,
            values_callable=lambda obj: [e.value for e in obj],
            native_enum=False,
        ),
        default=ConnectorStatus.AVAILABLE,
        nullable=False,
    )
    price_per_kwh: Mapped[float] = mapped_column(Float, nullable=False, default=3500.0)

    station: Mapped["ChargingStation"] = relationship(
        "ChargingStation",
        back_populates="connectors",
        lazy="selectin",
    )
    transactions: Mapped[list["Transaction"]] = relationship(
        "Transaction",
        back_populates="connector",
        cascade="all, delete-orphan",
    )
