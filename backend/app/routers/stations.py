import math
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import get_db
from app.core.redis import (
    cache_get_json,
    cache_set_json,
    invalidate_stations_cache,
)
from app.models.station import ChargingStation, Connector, ConnectorStatus
from app.schemas.station import (
    ConnectorCreate,
    ConnectorResponse,
    StationCreate,
    StationResponse,
    StationUpdate,
)

router = APIRouter(prefix="/stations", tags=["Charging Stations"])


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return round(2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 2)


@router.get(
    "",
    response_model=list[StationResponse],
    summary="Danh sách các trạm sạc (hỗ trợ tìm kiếm, lọc trạng thái và tìm trạm gần nhất)",
)
async def list_stations(
    search: str | None = Query(default=None, description="Tìm kiếm theo tên trạm hoặc địa chỉ"),
    connector_status: ConnectorStatus | None = Query(
        default=None,
        alias="status",
        description="Lọc trạm có ít nhất 1 súng sạc ở trạng thái này (Available, Charging, Maintenance)",
    ),
    lat: float | None = Query(default=None, ge=-90.0, le=90.0, description="Vĩ độ hiện tại của người dùng"),
    lng: float | None = Query(default=None, ge=-180.0, le=180.0, description="Kinh độ hiện tại của người dùng"),
    radius_km: float | None = Query(default=None, gt=0, description="Bán kính tìm kiếm (km)"),
    db: AsyncSession = Depends(get_db),
) -> list[StationResponse]:
    use_cache = (
        search is None
        and connector_status is None
        and lat is None
        and lng is None
        and radius_km is None
    )
    if use_cache:
        cached = await cache_get_json("stations:list")
        if cached is not None:
            return [StationResponse.model_validate(item) for item in cached]

    stmt = (
        select(ChargingStation)
        .options(selectinload(ChargingStation.connectors))
        .order_by(ChargingStation.station_id)
    )
    result = await db.execute(stmt)
    stations = result.scalars().all()

    responses: list[StationResponse] = []
    for st in stations:
        if search:
            q = search.strip().lower()
            if q not in st.station_name.lower() and q not in st.location_name.lower():
                continue

        if connector_status is not None:
            if not any(c.status == connector_status for c in st.connectors):
                continue

        dist: float | None = None
        if lat is not None and lng is not None:
            dist = _haversine_km(lat, lng, st.latitude, st.longitude)
            if radius_km is not None and dist > radius_km:
                continue

        station_resp = StationResponse(
            station_id=st.station_id,
            station_name=st.station_name,
            location_name=st.location_name,
            latitude=st.latitude,
            longitude=st.longitude,
            connectors=[ConnectorResponse.model_validate(c) for c in st.connectors],
            distance_km=dist,
        )
        responses.append(station_resp)

    if lat is not None and lng is not None:
        responses.sort(key=lambda item: item.distance_km if item.distance_km is not None else float("inf"))

    if use_cache:
        await cache_set_json(
            "stations:list",
            [r.model_dump() for r in responses],
            ttl=settings.STATION_CACHE_TTL,
        )

    return responses


@router.get(
    "/{station_id}",
    response_model=StationResponse,
    summary="Xem chi tiết một trạm sạc và danh sách súng sạc trên trụ",
)
async def get_station(
    station_id: int,
    db: AsyncSession = Depends(get_db),
) -> StationResponse:
    cache_key = f"stations:detail:{station_id}"
    cached = await cache_get_json(cache_key)
    if cached is not None:
        return StationResponse.model_validate(cached)

    stmt = (
        select(ChargingStation)
        .options(selectinload(ChargingStation.connectors))
        .where(ChargingStation.station_id == station_id)
    )
    result = await db.execute(stmt)
    station = result.scalar_one_or_none()
    if station is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy trạm sạc với ID {station_id}",
        )

    resp = StationResponse.model_validate(station)
    await cache_set_json(cache_key, resp.model_dump(), ttl=settings.STATION_CACHE_TTL)
    return resp


@router.post(
    "",
    response_model=StationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo mới một trạm sạc (có thể tạo kèm danh sách súng sạc)",
)
async def create_station(
    payload: StationCreate,
    db: AsyncSession = Depends(get_db),
) -> StationResponse:
    station = ChargingStation(
        station_name=payload.station_name.strip(),
        location_name=payload.location_name.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
    )
    for conn_in in payload.connectors:
        station.connectors.append(
            Connector(
                status=conn_in.status,
                price_per_kwh=conn_in.price_per_kwh,
            )
        )

    db.add(station)
    await db.commit()

    stmt = (
        select(ChargingStation)
        .options(selectinload(ChargingStation.connectors))
        .where(ChargingStation.station_id == station.station_id)
    )
    result = await db.execute(stmt)
    created_station = result.scalar_one()

    await invalidate_stations_cache(station.station_id)
    return StationResponse.model_validate(created_station)


@router.put(
    "/{station_id}",
    response_model=StationResponse,
    summary="Cập nhật thông tin trạm sạc",
)
@router.patch(
    "/{station_id}",
    response_model=StationResponse,
    summary="Cập nhật một phần thông tin trạm sạc",
)
async def update_station(
    station_id: int,
    payload: StationUpdate,
    db: AsyncSession = Depends(get_db),
) -> StationResponse:
    stmt = (
        select(ChargingStation)
        .options(selectinload(ChargingStation.connectors))
        .where(ChargingStation.station_id == station_id)
    )
    result = await db.execute(stmt)
    station = result.scalar_one_or_none()
    if station is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy trạm sạc với ID {station_id}",
        )

    if payload.station_name is not None:
        station.station_name = payload.station_name.strip()
    if payload.location_name is not None:
        station.location_name = payload.location_name.strip()
    if payload.latitude is not None:
        station.latitude = payload.latitude
    if payload.longitude is not None:
        station.longitude = payload.longitude

    await db.commit()
    await db.refresh(station)
    await invalidate_stations_cache(station_id)
    return StationResponse.model_validate(station)


@router.delete(
    "/{station_id}",
    summary="Xóa một trạm sạc",
)
async def delete_station(
    station_id: int,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    stmt = (
        select(ChargingStation)
        .options(selectinload(ChargingStation.connectors))
        .where(ChargingStation.station_id == station_id)
    )
    result = await db.execute(stmt)
    station = result.scalar_one_or_none()
    if station is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy trạm sạc với ID {station_id}",
        )

    if any(c.status == ConnectorStatus.CHARGING for c in station.connectors):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Không thể xóa trạm sạc đang có súng sạc hoạt động (Charging)",
        )

    await db.delete(station)
    await db.commit()
    await invalidate_stations_cache(station_id)
    return {"message": f"Đã xóa trạm sạc #{station_id} thành công"}


@router.post(
    "/{station_id}/connectors",
    response_model=ConnectorResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Thêm súng sạc (Connector) mới vào trạm sạc",
)
async def add_connector_to_station(
    station_id: int,
    payload: ConnectorCreate,
    db: AsyncSession = Depends(get_db),
) -> ConnectorResponse:
    result = await db.execute(
        select(ChargingStation).where(ChargingStation.station_id == station_id)
    )
    station = result.scalar_one_or_none()
    if station is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy trạm sạc với ID {station_id}",
        )

    connector = Connector(
        station_id=station_id,
        status=payload.status,
        price_per_kwh=payload.price_per_kwh,
    )
    db.add(connector)
    await db.commit()
    await db.refresh(connector)

    await invalidate_stations_cache(station_id)
    return ConnectorResponse.model_validate(connector)
