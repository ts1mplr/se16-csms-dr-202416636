from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

from app.models import ConnectorStatus

# Tiền / điện năng trả về dạng số (không phải chuỗi) cho frontend dễ dùng
Number = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Auth / User ----------
class UserRegister(BaseModel):
    username: Annotated[str, Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")]
    password: Annotated[str, Field(min_length=8, max_length=128)]


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserRead(ORMModel):
    user_id: int
    username: str
    balance: Number
    is_admin: bool


class TopUp(BaseModel):
    amount: Annotated[Decimal, Field(gt=0, le=100_000_000, decimal_places=2)]


class UserAdminUpdate(BaseModel):
    is_admin: bool


# ---------- Connector ----------
class ConnectorCreate(BaseModel):
    price_per_kwh: Annotated[Decimal, Field(ge=0, lt=10**8, decimal_places=2)]
    status: ConnectorStatus = ConnectorStatus.AVAILABLE


class ConnectorUpdate(BaseModel):
    price_per_kwh: Annotated[Decimal, Field(ge=0, lt=10**8, decimal_places=2)] | None = None
    status: ConnectorStatus | None = None


class ConnectorRead(ORMModel):
    connector_id: int
    station_id: int
    status: ConnectorStatus
    price_per_kwh: Number


# ---------- Station ----------
class StationBase(BaseModel):
    station_name: Annotated[str, Field(min_length=1, max_length=150)]
    location_name: Annotated[str, Field(min_length=1, max_length=255)]
    latitude: Annotated[float, Field(ge=-90, le=90)]
    longitude: Annotated[float, Field(ge=-180, le=180)]


class StationCreate(StationBase):
    connectors: list[ConnectorCreate] = []


class StationUpdate(BaseModel):
    station_name: Annotated[str, Field(min_length=1, max_length=150)] | None = None
    location_name: Annotated[str, Field(min_length=1, max_length=255)] | None = None
    latitude: Annotated[float, Field(ge=-90, le=90)] | None = None
    longitude: Annotated[float, Field(ge=-180, le=180)] | None = None


class StationRead(ORMModel, StationBase):
    station_id: int
    connectors: list[ConnectorRead] = []
    distance_km: float | None = None


# ---------- Transaction ----------
class TransactionStart(BaseModel):
    connector_id: int


class TransactionRead(ORMModel):
    transaction_id: int
    user_id: int
    username: str
    connector_id: int
    station_id: int
    station_name: str
    price_per_kwh: Number
    start_time: datetime
    end_time: datetime | None
    energy_consumed: Number | None
    total_cost: Number | None


class ActiveTransactionRead(TransactionRead):
    """Phiên sạc đang chạy kèm ước tính tại thời điểm hiện tại."""

    estimated_energy: Number = Decimal("0")
    estimated_cost: Number = Decimal("0")
    server_time: datetime | None = None


# ---------- Admin ----------
class AdminStats(BaseModel):
    total_users: int
    total_stations: int
    connectors_by_status: dict[str, int]
    total_transactions: int
    active_transactions: int
    total_energy_kwh: float
    total_revenue: float
