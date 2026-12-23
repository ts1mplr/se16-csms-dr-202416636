from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, computed_field

ChargerStatus = Literal["available", "charging", "offline"]


# ------------------------------- Auth / User -------------------------------
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    is_admin: bool
    balance: float
    paid_seconds: int
    bonus_seconds: int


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
    amount: int = Field(strict=True, gt=0, le=100_000_000)


# --------------------------------- Station ---------------------------------
class ReservationBrief(BaseModel):
    id: int
    start_time: datetime
    end_time: datetime


class ActiveSessionBrief(BaseModel):
    id: int
    start_time: datetime


class ChargerOut(BaseModel):
    status_reason: str | None = None
    id: int
    code: str
    status: str
    is_charging: bool
    reserved_now: bool
    reserved_for_me: bool = False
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
    charger_id: int = Field(strict=True, gt=0, le=2**63 - 1)
    start_time: AwareDatetime
    end_time: AwareDatetime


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
    charger_id: int = Field(strict=True, gt=0, le=2**63 - 1)


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    charger_id: int
    start_time: datetime
    end_time: datetime | None
    total_amount: float
    status: str
    station_id: int | None = None
    charger_code: str | None = None
    station_address: str | None = None
    price_per_hour: float | None = None
    reservation_id: int | None
    deposit_amount: float = 0
    paid_seconds: int
    used_bonus: int
    earned_bonus: int
    reason: str | None
    refund_amount: float = 0
    processed_at: datetime | None = None
    deadline: datetime | None = None
    deadline_reason: Literal["funds", "handover"] | None = None

    @computed_field
    @property
    def additional_charge(self) -> float | None:
        if self.status != "completed":
            return None
        return max(0, self.total_amount - self.deposit_amount)


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int | None
    reservation_id: int | None
    kind: str
    status: str
    external_ref: str | None
    user_id: int
    amount: float
    paid_at: datetime | None
    charger_code: str | None = None
    station_address: str | None = None
    username: str | None = None


# ---------------------------------- Admin ----------------------------------
class AdminStationIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    address: str = Field(min_length=3, max_length=255)
    lat: Decimal = Field(ge=Decimal("-90"), le=Decimal("90"))
    lon: Decimal = Field(ge=Decimal("-180"), le=Decimal("180"))
    price_per_hour: Decimal = Field(ge=1, le=Decimal("99999999"), decimal_places=0)


class AdminChargerIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    code: str = Field(min_length=1, max_length=50)


class ChargerStatusIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    reason: str = Field(default="Điều chỉnh vận hành", min_length=1, max_length=255)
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
