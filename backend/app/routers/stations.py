"""Router công khai: bản đồ trạm sạc và tìm kiếm theo địa chỉ (UC-02)."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from ..db import queries
from ..deps import DbSession
from ..schemas import StationDetailOut, StationOut
from ..services import station_service

router = APIRouter(prefix="/api/stations", tags=["stations"])


@router.get("", response_model=list[StationOut])
async def list_stations(
    db: DbSession,
    q: Annotated[str | None, Query(max_length=255)] = None,
) -> list[StationOut]:
    return await station_service.list_station_outputs(db, q)


@router.get("/{station_id}", response_model=StationDetailOut)
async def station_detail(station_id: int, db: DbSession) -> StationDetailOut:
    station = await queries.stations.get_station(db, station_id)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")
    return await station_service.build_station_detail(db, station)
