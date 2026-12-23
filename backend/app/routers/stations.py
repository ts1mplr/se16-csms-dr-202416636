"""Router công khai: bản đồ trạm sạc và tìm kiếm theo địa chỉ."""

from math import cos, radians, sin
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from ..db import queries
from ..deps import DbSession, OptionalUser, ResourceId
from ..schemas import StationDetailOut, StationOut
from ..services import station_service, routing

router = APIRouter(prefix="/api/stations", tags=["stations"])

class RouteStep(BaseModel):
    name: str
    distance_m: float


class StationRouteOut(BaseModel):
    coordinates: list[tuple[float, float]]
    origin: tuple[float, float]
    destination: tuple[float, float]
    distance_m: float
    access_distance_m: float
    origin_access_m: float
    destination_access_m: float
    steps: list[RouteStep]


@router.get("/{station_id}/route", response_model=StationRouteOut)
async def station_route(station_id: ResourceId, db: DbSession,
                        lat: float = Query(ge=-90, le=90),
                        lon: float = Query(ge=-180, le=180)):
    station = await queries.stations.get_station(db, station_id)
    if station is None:
        raise HTTPException(404, "Không tìm thấy trạm sạc.")
    destination = (float(station.lat), float(station.lon))
    await db.rollback()
    return await routing.find_route((lat, lon), destination)


@router.get("", response_model=list[StationOut])
async def list_stations(
    db: DbSession,
    lat: float | None = Query(None, ge=-90, le=90),
    lon: float | None = Query(None, ge=-180, le=180),
    q: Annotated[str | None, Query(max_length=255)] = None,
) -> list[StationOut]:
    if (lat is None) != (lon is None):
        raise HTTPException(422, "Cần cả vĩ độ và kinh độ.")
    stations = await station_service.list_station_outputs(db, q)
    if lat is not None:
        stations.sort(key=lambda s: sin(radians(s.lat - lat) / 2) ** 2
                      + cos(radians(lat)) * cos(radians(s.lat)) * sin(radians(s.lon - lon) / 2) ** 2)
    return stations


@router.get("/{station_id}", response_model=StationDetailOut)
async def station_detail(station_id: ResourceId, db: DbSession, user: OptionalUser) -> StationDetailOut:
    station = await queries.stations.get_station(db, station_id)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")
    return await station_service.build_station_detail(db, station, user.id if user else None)
