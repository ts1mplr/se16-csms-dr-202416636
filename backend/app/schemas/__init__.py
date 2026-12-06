from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ChargerStatus = Literal["available", "charging", "offline"]


# ------------------------------- Auth / User -------------------------------
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    is_admin: bool
    balance: float


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=6, max_length=128)


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)


class TopUpIn(BaseModel):
    amount: int = Field(gt=0, le=100_000_000)


# --------------------------------- Station ---------------------------------
class ReservationBrief(BaseModel):
    id: int
    start_time: datetime
    end_time: datetime


class ActiveSessionBrief(BaseModel):
    id: int
    start_time: datetime
    is_guest: bool


class ChargerOut(BaseModel):
    id: int
    code: str
    status: str
    is_charging: bool
    reserved_now: bool
    next_reservation: ReservationBrief | None = None
    reservations: list[ReservationBrief] = []
    active_session: ActiveSessionBrief | None = None


class StationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    address: str
    lat: float
    lon: float
    price_per_hour: float
    charger_count: int = 0
    available_count: int = 0
    charging_count: int = 0


class StationDetailOut(BaseModel):
    station: StationOut
    chargers: list[ChargerOut]


# ------------------------------- Reservation -------------------------------
class ReservationCreateIn(BaseModel):
    charger_id: int
    start_time: datetime
    end_time: datetime


class ReservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    charger_id: int
    start_time: datetime
    end_time: datetime
    deposit_amount: float
    refund_amount: float
    status: str
    charger_code: str | None = None
    station_address: str | None = None


# --------------------------------- Session ---------------------------------
class SessionStartIn(BaseModel):
    charger_id: int


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    charger_id: int
    start_time: datetime
    end_time: datetime | None
    total_amount: float
    status: str
    station_id: int | None = None
    charger_code: str | None = None
    station_address: str | None = None
    price_per_hour: float | None = None
    guest_token: str | None = None


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    user_id: int | None
    amount: float
    paid_at: datetime | None
    charger_code: str | None = None
    station_address: str | None = None
    username: str | None = None


# ---------------------------------- Admin ----------------------------------
class AdminStationIn(BaseModel):
    address: str = Field(min_length=3, max_length=255)
    lat: Decimal = Field(ge=Decimal("-90"), le=Decimal("90"))
    lon: Decimal = Field(ge=Decimal("-180"), le=Decimal("180"))
    price_per_hour: Decimal = Field(gt=0, le=Decimal("100000000.00"))


class AdminChargerIn(BaseModel):
    code: str = Field(min_length=1, max_length=50)


class ChargerStatusIn(BaseModel):
    status: Literal["available", "offline"]


class OverviewOut(BaseModel):
    total_stations: int
    total_chargers: int
    chargers_available: int
    chargers_charging: int
    chargers_offline: int
    active_sessions: int
    booked_reservations: int
    completed_sessions: int
    total_revenue: float
    total_refunded: float
