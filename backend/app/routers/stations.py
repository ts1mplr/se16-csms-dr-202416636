from datetime import datetime
import unicodedata
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import utcnow
from ..models import Charger, ChargingSession, Reservation, Station
from ..schemas import (
    ActiveSessionBrief,
    ChargerOut,
    ReservationBrief,
    StationDetailOut,
    StationOut,
)

router = APIRouter(prefix="/api/stations", tags=["stations"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


def station_to_out(station: Station, chargers: list[Charger]) -> StationOut:
    return StationOut(
        id=station.id,
        address=station.address,
        lat=float(station.lat),
        lon=float(station.lon),
        price_per_hour=float(station.price_per_hour),
        charger_count=len(chargers),
        available_count=sum(1 for c in chargers if c.status == "available"),
        charging_count=sum(1 for c in chargers if c.status == "charging"),
    )


def charger_to_out(
    charger: Charger,
    active_session: ChargingSession | None,
    reservations: list[Reservation],
    now: datetime,
) -> ChargerOut:
    reserved_now = any(r.start_time <= now < r.end_time for r in reservations)
    upcoming = next((r for r in reservations if r.start_time > now), None)
    return ChargerOut(
        id=charger.id,
        code=charger.code,
        status=charger.status,
        is_charging=active_session is not None,
        reserved_now=reserved_now,
        next_reservation=(
            ReservationBrief(
                id=upcoming.id, start_time=upcoming.start_time, end_time=upcoming.end_time
            )
            if upcoming is not None
            else None
        ),
        reservations=[
            ReservationBrief(id=r.id, start_time=r.start_time, end_time=r.end_time)
            for r in reservations
        ],
        active_session=(
            ActiveSessionBrief(
                id=active_session.id,
                start_time=active_session.start_time,
                is_guest=active_session.user_id is None,
            )
            if active_session is not None
            else None
        ),
    )


async def build_station_detail(db: AsyncSession, station: Station) -> StationDetailOut:
    now = utcnow()
    chargers = list(
        (
            await db.scalars(
                select(Charger)
                .where(Charger.station_id == station.id)
                .order_by(Charger.code)
            )
        ).all()
    )
    charger_ids = [c.id for c in chargers]

    active_map: dict[int, ChargingSession] = {}
    reservations_map: dict[int, list[Reservation]] = {}

    if charger_ids:
        active_sessions = (
            await db.scalars(
                select(ChargingSession).where(
                    ChargingSession.charger_id.in_(charger_ids),
                    ChargingSession.status == "charging",
                )
            )
        ).all()
        active_map = {s.charger_id: s for s in active_sessions}

        reservations = (
            await db.scalars(
                select(Reservation)
                .where(
                    Reservation.charger_id.in_(charger_ids),
                    Reservation.status == "booked",
                    Reservation.end_time > now,
                )
                .order_by(Reservation.start_time)
            )
        ).all()
        for reservation in reservations:
            reservations_map.setdefault(reservation.charger_id, []).append(reservation)

    return StationDetailOut(
        station=station_to_out(station, chargers),
        chargers=[
            charger_to_out(
                charger,
                active_map.get(charger.id),
                reservations_map.get(charger.id, []),
                now,
            )
            for charger in chargers
        ],
    )


def normalize_vi(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower())
    without_marks = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return without_marks.replace("đ", "d")


@router.get("", response_model=list[StationOut])
async def list_stations(
    db: DbSession,
    q: Annotated[str | None, Query(max_length=255)] = None,
) -> list[StationOut]:
    statement = select(Station).order_by(Station.address)
    stations = list((await db.scalars(statement)).all())
    if q and q.strip():
        needle = normalize_vi(q.strip())
        stations = [s for s in stations if needle in normalize_vi(s.address)]
    if not stations:
        return []

    chargers = list(
        (
            await db.scalars(
                select(Charger).where(
                    Charger.station_id.in_([station.id for station in stations])
                )
            )
        ).all()
    )
    by_station: dict[int, list[Charger]] = {}
    for charger in chargers:
        by_station.setdefault(charger.station_id, []).append(charger)

    return [station_to_out(station, by_station.get(station.id, [])) for station in stations]


@router.get("/{station_id}", response_model=StationDetailOut)
async def station_detail(station_id: int, db: DbSession) -> StationDetailOut:
    station = await db.get(Station, station_id)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")
    return await build_station_detail(db, station)
