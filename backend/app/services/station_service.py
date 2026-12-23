"""Nghiệp vụ đọc (read model) cho trạm/trụ sạc.

Dùng chung bởi router công khai ``/api/stations`` và router quản trị ``/api/admin``.
"""

import unicodedata
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import queries
from ..models import Charger, ChargingSession, Reservation, Station
from ..schemas import (
    ActiveSessionBrief,
    ChargerOut,
    ReservationBrief,
    StationDetailOut,
    StationOut,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def normalize_vi(text: str) -> str:
    """Bỏ dấu tiếng Việt để tìm kiếm không phân biệt dấu/hoa-thường."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    without_marks = "".join(
        ch for ch in decomposed if unicodedata.category(ch) != "Mn"
    )
    return without_marks.replace("đ", "d")


def station_to_out(station: Station, chargers: list[Charger], held: set[int] | None = None) -> StationOut:
    return StationOut(
        id=station.id,
        address=station.address,
        lat=float(station.lat),
        lon=float(station.lon),
        price_per_hour=float(station.price_per_hour),
        charger_count=len(chargers),
        available_count=sum(1 for c in chargers if c.status == "available" and not (held and c.id in held)),
        charging_count=sum(1 for c in chargers if c.status == "charging"),
    )


def charger_to_out(
    charger: Charger,
    active_session: ChargingSession | None,
    reservations: list[Reservation],
    now: datetime,
    user_id: int | None = None,
) -> ChargerOut:
    current = next((r for r in reservations if r.start_time <= now < r.end_time), None)
    reserved_now = current is not None
    upcoming = next((r for r in reservations if r.start_time > now), None)
    return ChargerOut(
        id=charger.id,
        code=charger.code,
        status_reason=charger.status_reason,
        status=charger.status,
        is_charging=active_session is not None,
        reserved_now=reserved_now,
        reserved_for_me=bool(current and current.user_id == user_id),
        next_reservation=(
            ReservationBrief(
                id=upcoming.id,
                start_time=upcoming.start_time,
                end_time=upcoming.end_time,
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
            )
            if active_session is not None
            else None
        ),
    )


async def build_station_detail(
    db: AsyncSession, station: Station, user_id: int | None = None
) -> StationDetailOut:
    """Dựng chi tiết trạm kèm trạng thái trụ, phiên đang sạc và lịch giữ chỗ."""
    now = utcnow()
    chargers = await queries.chargers.list_chargers_by_station(db, station.id)
    charger_ids = [c.id for c in chargers]

    active_map: dict[int, ChargingSession] = {}
    reservations_map: dict[int, list[Reservation]] = {}

    if charger_ids:
        active_sessions = await queries.sessions.list_active_by_chargers(
            db, charger_ids
        )
        active_map = {s.charger_id: s for s in active_sessions}

        reservations = await queries.reservations.list_active_reservations_for_chargers(
            db, charger_ids, now
        )
        for reservation in reservations:
            reservations_map.setdefault(reservation.charger_id, []).append(reservation)

    return StationDetailOut(
        station=station_to_out(station, chargers, {cid for cid, slots in reservations_map.items()
                                                    if any(s.start_time <= now for s in slots)}),
        chargers=[
            charger_to_out(
                charger,
                active_map.get(charger.id),
                reservations_map.get(charger.id, []),
                now,
                user_id,
            )
            for charger in chargers
        ],
    )


async def list_station_outputs(
    db: AsyncSession, keyword: str | None = None
) -> list[StationOut]:
    """Danh sách trạm, lọc theo địa chỉ tiếng Việt không dấu khi có ``keyword``."""
    stations = await queries.stations.list_stations(db)
    if keyword and keyword.strip():
        needle = normalize_vi(keyword.strip())
        stations = [s for s in stations if needle in normalize_vi(s.address)]
    if not stations:
        return []

    chargers = await queries.chargers.list_chargers_by_station_ids(
        db, [station.id for station in stations]
    )
    now = utcnow()
    slots = await queries.reservations.list_active_reservations_for_chargers(
        db, [charger.id for charger in chargers], now
    )
    held = {slot.charger_id for slot in slots if slot.start_time <= now}
    by_station: dict[int, list[Charger]] = {}
    for charger in chargers:
        by_station.setdefault(charger.station_id, []).append(charger)

    return [
        station_to_out(station, by_station.get(station.id, []), held) for station in stations
    ]


async def charger_output(db: AsyncSession, charger: Charger) -> ChargerOut:
    """Lấy ``ChargerOut`` của một trụ (tái sử dụng logic dựng chi tiết trạm)."""
    station = await queries.stations.get_station(db, charger.station_id)
    if station is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm của trụ sạc."
        )
    detail = await build_station_detail(db, station)
    for item in detail.chargers:
        if item.id == charger.id:
            return item

    raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")


__all__ = [
    "build_station_detail",
    "charger_output",
    "charger_to_out",
    "list_station_outputs",
    "normalize_vi",
    "station_to_out",
    "utcnow",
]
