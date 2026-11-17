from pydantic import BaseModel, ConfigDict, Field

from app.models.station import ConnectorStatus


class ConnectorBase(BaseModel):
    status: ConnectorStatus = Field(default=ConnectorStatus.AVAILABLE, description="Trạng thái súng sạc")
    price_per_kwh: float = Field(..., gt=0, description="Đơn giá điện sạc (VNĐ/kWh)")


class ConnectorCreate(ConnectorBase):
    pass


class ConnectorUpdate(BaseModel):
    status: ConnectorStatus | None = None
    price_per_kwh: float | None = Field(default=None, gt=0)


class ConnectorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    connector_id: int
    station_id: int
    status: ConnectorStatus
    price_per_kwh: float


class StationBase(BaseModel):
    station_name: str = Field(..., min_length=1, max_length=255, description="Tên trụ hiển thị")
    location_name: str = Field(..., min_length=1, max_length=500, description="Địa chỉ đặt trụ")
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Vĩ độ")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Kinh độ")


class StationCreate(StationBase):
    connectors: list[ConnectorCreate] = Field(
        default_factory=list,
        description="Danh sách các súng sạc khởi tạo kèm theo trụ",
    )


class StationUpdate(BaseModel):
    station_name: str | None = Field(default=None, min_length=1, max_length=255)
    location_name: str | None = Field(default=None, min_length=1, max_length=500)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)


class StationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    station_id: int
    station_name: str
    location_name: str
    latitude: float
    longitude: float
    connectors: list[ConnectorResponse] = Field(default_factory=list)
    distance_km: float | None = Field(default=None, description="Khoảng cách tính theo km (nếu truyền tọa độ)")
