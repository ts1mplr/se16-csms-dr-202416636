from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class StartChargingRequest(BaseModel):
    connector_id: int = Field(..., gt=0, description="ID súng sạc cần bắt đầu sạc")
    power_kw: float | None = Field(
        default=None,
        gt=0,
        description="Công suất sạc giả lập (kW). Mặc định lấy theo cấu hình hệ thống",
    )


class StopChargingRequest(BaseModel):
    transaction_id: int | None = Field(
        default=None,
        gt=0,
        description="ID phiên sạc cần dừng (nếu bỏ trống sẽ dừng phiên đang hoạt động của user)",
    )
    energy_consumed: float | None = Field(
        default=None,
        ge=0,
        description="Sản lượng điện tiêu thụ thực tế (kWh). Nếu bỏ trống hệ thống tự tính theo thời gian sạc",
    )


class MeterUpdateRequest(BaseModel):
    energy_consumed: float = Field(
        ...,
        ge=0,
        description="Sản lượng điện tiêu thụ tích lũy hiện tại (kWh)",
    )


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    transaction_id: int
    user_id: int
    connector_id: int
    start_time: datetime
    end_time: datetime | None = None
    energy_consumed: float
    total_cost: float
    station_id: int | None = None
    station_name: str | None = None
    location_name: str | None = None
    price_per_kwh: float | None = None
    is_active: bool = False


class ChargingProgressResponse(BaseModel):
    transaction_id: int
    user_id: int
    connector_id: int
    station_id: int
    station_name: str
    location_name: str
    price_per_kwh: float
    power_kw: float
    start_time: datetime
    elapsed_seconds: float
    energy_consumed: float
    estimated_cost: float
    user_balance: float
    remaining_balance: float
    is_active: bool = True
