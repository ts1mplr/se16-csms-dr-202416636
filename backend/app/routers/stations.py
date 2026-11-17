import math

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.deps import DB, AdminUser
from app.models import ChargingStation, Connector, ConnectorStatus, Transaction
from app.schemas import (
    ConnectorCreate,
    ConnectorRead,
    StationCreate,
    StationRead,
    StationUpdate,
)

router = APIRouter(prefix="/stations", tags=["Stations"])


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


async def _get_station(db, station_id: int) -> ChargingStation:
    station = await db.get(ChargingStation, station_id)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc")
    return station


@router.get("", response_model=list[StationRead])
async def list_stations(
    db: DB,
    q: str | None = Query(None, description="Tìm theo tên trụ / địa chỉ"),
    lat: float | None = Query(None, ge=-90, le=90),
    lng: float | None = Query(None, ge=-180, le=180),
    radius_km: float | None = Query(None, gt=0, description="Cần kèm lat & lng"),
    available_only: bool = Query(False, description="Chỉ trụ còn súng Available"),
):
    stmt = select(ChargingStation).order_by(ChargingStation.station_id)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            ChargingStation.station_name.ilike(like) | ChargingStation.location_name.ilike(like)
        )
    stations = (await db.scalars(stmt)).all()

    if available_only:
        stations = [
            s for s in stations if any(c.status == ConnectorStatus.AVAILABLE for c in s.connectors)
        ]

    result = [StationRead.model_validate(s) for s in stations]
    if lat is not None and lng is not None:
        for s in result:
            s.distance_km = round(_haversine_km(lat, lng, s.latitude, s.longitude), 3)
        if radius_km is not None:
            result = [s for s in result if s.distance_km <= radius_km]
        result.sort(key=lambda s: s.distance_km)
    return result


@router.get("/{station_id}", response_model=StationRead)
async def get_station(station_id: int, db: DB):
    return await _get_station(db, station_id)


@router.post("", response_model=StationRead, status_code=status.HTTP_201_CREATED)
async def create_station(data: StationCreate, _: AdminUser, db: DB):
    station = ChargingStation(
        **data.model_dump(exclude={"connectors"}),
        connectors=[Connector(**c.model_dump()) for c in data.connectors],
    )
    db.add(station)
    await db.commit()
    await db.refresh(station, attribute_names=["connectors"])
    return station


@router.patch("/{station_id}", response_model=StationRead)
async def update_station(station_id: int, data: StationUpdate, _: AdminUser, db: DB):
    station = await _get_station(db, station_id)
    for key, value in data.model_dump(exclude_unset=True).items():
        if value is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"{key} không được null")
        setattr(station, key, value)
    await db.commit()
    return station


@router.delete("/{station_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_station(station_id: int, _: AdminUser, db: DB):
    station = await _get_station(db, station_id)
    connector_ids = [c.connector_id for c in station.connectors]
    if connector_ids:
        used = await db.scalar(
            select(Transaction.transaction_id)
            .where(Transaction.connector_id.in_(connector_ids))
            .limit(1)
        )
        if used is not None:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "Trạm đã có lịch sử giao dịch, không thể xoá"
            )
    await db.delete(station)
    await db.commit()


@router.post(
    "/{station_id}/connectors",
    response_model=ConnectorRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Connectors"],
)
async def add_connector(station_id: int, data: ConnectorCreate, _: AdminUser, db: DB):
    if data.status == ConnectorStatus.CHARGING:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Không thể tạo súng ở trạng thái Charging"
        )
    await _get_station(db, station_id)
    connector = Connector(station_id=station_id, **data.model_dump())
    db.add(connector)
    await db.commit()
    return connector
