"""Router quản trị: thống kê, CRUD trạm/trụ, đổi trạng thái & lịch sử."""

from typing import Any

from fastapi import APIRouter, HTTPException, status

from ..db import queries, transaction
from ..deps import CurrentAdmin, DbSession, ResourceId
from ..models import Charger
from ..schemas import (
    AdminChargerIn,
    AdminStationIn,
    ChargerOut,
    ChargerStatusIn,
    OverviewOut,
    PaymentOut,
    ReservationOut,
    SessionOut,
    StationDetailOut,
    StationOut,
)
from ..services import charger_service, station_service
from ..services.pricing import money
from ..services.ticker import synchronize

operations = APIRouter(prefix="/api", tags=["admin"])
router = APIRouter(prefix="/api/admin", tags=["admin"])


async def _has_history(db: DbSession, charger_ids: list[int]) -> bool:
    if not charger_ids:
        return False
    sessions = await queries.sessions.count_sessions_for_chargers(db, charger_ids)
    reservations = await queries.reservations.count_reservations_for_chargers(
        db, charger_ids
    )
    return bool(sessions or reservations)


# --------------------------------- Overview --------------------------------
@router.get("/overview", response_model=OverviewOut)
async def overview(db: DbSession, _admin: CurrentAdmin) -> OverviewOut:
    total_stations = await queries.stations.count_stations(db)
    total_chargers = await queries.chargers.count_chargers(db)
    status_counts = await queries.chargers.count_chargers_by_status(db)

    active_sessions = await queries.sessions.count_sessions_by_status(db, "charging")
    completed_sessions = await queries.sessions.count_sessions_by_status(
        db, "completed"
    )
    booked_reservations = await queries.reservations.count_booked_reservations(db)
    revenue = await queries.payments.sum_revenue(db)
    refunded = await queries.reservations.sum_refunded(db)

    return OverviewOut(
        total_stations=total_stations,
        total_chargers=total_chargers,
        chargers_available=status_counts.get("available", 0),
        chargers_charging=status_counts.get("charging", 0),
        chargers_offline=status_counts.get("offline", 0),
        active_sessions=active_sessions,
        booked_reservations=booked_reservations,
        completed_sessions=completed_sessions,
        total_revenue=float(revenue),
        total_refunded=float(refunded),
    )


# --------------------------------- Stations --------------------------------
@router.get("/stations", response_model=list[StationOut])
async def list_stations(db: DbSession, _admin: CurrentAdmin) -> list[StationOut]:
    return await station_service.list_station_outputs(db)


@router.get("/stations/{station_id}", response_model=StationDetailOut)
async def station_detail(
    station_id: ResourceId, db: DbSession, _admin: CurrentAdmin
) -> StationDetailOut:
    station = await queries.stations.get_station(db, station_id)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")
    return await station_service.build_station_detail(db, station)


@router.post("/stations", response_model=StationOut, status_code=201)
async def create_station(
    payload: AdminStationIn, db: DbSession, _admin: CurrentAdmin
) -> StationOut:
    async with transaction(db):
        station = await queries.stations.create_station(
            db,
            address=payload.address,
            lat=payload.lat,
            lon=payload.lon,
            price_per_hour=money(payload.price_per_hour),
        )
    await db.refresh(station)
    return station_service.station_to_out(station, [])


@router.put("/stations/{station_id}", response_model=StationOut)
async def update_station(
    station_id: ResourceId, payload: AdminStationIn, db: DbSession, _admin: CurrentAdmin
) -> StationOut:
    await synchronize(db)
    station = await queries.stations.get_station(db, station_id, for_update=True)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")

    async with transaction(db):
        station.address = payload.address
        station.lat = payload.lat
        station.lon = payload.lon
        station.price_per_hour = money(payload.price_per_hour)

    await db.refresh(station)
    chargers = await queries.chargers.list_chargers_by_station(db, station.id)
    return station_service.station_to_out(station, chargers)


@router.delete("/stations/{station_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_station(station_id: ResourceId, db: DbSession, _admin: CurrentAdmin) -> None:
    await synchronize(db)
    station = await queries.stations.get_station(db, station_id)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")

    charger_ids = await queries.chargers.list_charger_ids_by_station(db, station_id)
    if await _has_history(db, charger_ids):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Trạm đã có lịch sử đặt chỗ/phiên sạc nên không thể xoá. "
            "Hãy chuyển các trụ sang offline nếu muốn ngừng phục vụ.",
        )

    async with transaction(db):
        await db.delete(station)


# --------------------------------- Chargers --------------------------------
@router.post("/stations/{station_id}/chargers", response_model=ChargerOut, status_code=201)
async def create_charger(
    station_id: ResourceId, payload: AdminChargerIn, db: DbSession, _admin: CurrentAdmin
) -> ChargerOut:
    await synchronize(db)
    station = await queries.stations.get_station(db, station_id, for_update=True)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")

    if await queries.chargers.charger_code_exists(db, station_id, payload.code):
        raise HTTPException(status.HTTP_409_CONFLICT, "Mã trụ đã tồn tại trong trạm này.")

    async with transaction(db):
        charger = await queries.chargers.create_charger(
            db, station_id=station_id, code=payload.code, status="available"
        )
    await db.refresh(charger)
    return await station_service.charger_output(db, charger)


@router.put("/chargers/{charger_id}", response_model=ChargerOut)
async def update_charger(
    charger_id: ResourceId, payload: AdminChargerIn, db: DbSession, _admin: CurrentAdmin
) -> ChargerOut:
    await synchronize(db)
    charger = await queries.chargers.get_charger(db, charger_id, for_update=True)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")

    if await queries.chargers.charger_code_exists(
        db, charger.station_id, payload.code, exclude_charger_id=charger.id
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, "Mã trụ đã tồn tại trong trạm này.")

    async with transaction(db):
        charger.code = payload.code

    await db.refresh(charger)
    return await station_service.charger_output(db, charger)


@router.delete("/chargers/{charger_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_charger(charger_id: ResourceId, db: DbSession, _admin: CurrentAdmin) -> None:
    await synchronize(db)
    charger = await queries.chargers.get_charger(db, charger_id)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")
    if await _has_history(db, [charger.id]):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Trụ đã có lịch sử đặt chỗ/phiên sạc nên không thể xoá. "
            "Hãy chuyển trụ sang offline thay vì xoá.",
        )

    async with transaction(db):
        await db.delete(charger)


@operations.patch("/chargers/{charger_id}")
@router.post("/chargers/{charger_id}/status", response_model=dict[str, Any])
async def change_charger_status(
    charger_id: ResourceId, payload: ChargerStatusIn, db: DbSession, _admin: CurrentAdmin
) -> dict[str, Any]:
    if payload.status == "offline":
        charger, stopped, refunded = await charger_service.set_offline(db, charger_id, payload.reason)
    else:
        charger: Charger = await charger_service.set_available(db, charger_id, payload.reason)
        stopped, refunded = 0, 0

    return {
        "charger": (await station_service.charger_output(db, charger)).model_dump(),
        "stopped_sessions": stopped,
        "refunded_reservations": refunded,
    }


# --------------------------------- History ---------------------------------
@router.get("/sessions", response_model=list[SessionOut])
async def list_sessions(
    db: DbSession, _admin: CurrentAdmin, limit: int = 100
) -> list[SessionOut]:
    rows = await queries.sessions.list_all_sessions_with_details(
        db, min(max(limit, 1), 500)
    )
    return [
        SessionOut.model_validate(session).model_copy(
            update={
                "charger_code": code,
                "station_address": address,
                "price_per_hour": float(session.price_per_hour),
                "deposit_amount": float(deposit),
            }
        )
        for session, code, address, deposit in rows
    ]


@router.get("/reservations", response_model=list[ReservationOut])
async def list_reservations(
    db: DbSession, _admin: CurrentAdmin, limit: int = 100
) -> list[ReservationOut]:
    rows = await queries.reservations.list_all_reservations_with_details(
        db, min(max(limit, 1), 500)
    )
    return [
        ReservationOut.model_validate(reservation).model_copy(
            update={"charger_code": code, "station_address": address}
        )
        for reservation, code, address in rows
    ]


@router.get("/payments", response_model=list[PaymentOut])
async def list_payments(
    db: DbSession, _admin: CurrentAdmin, limit: int = 100
) -> list[PaymentOut]:
    rows = await queries.payments.list_all_payments_with_details(
        db, min(max(limit, 1), 500)
    )
    return [
        PaymentOut.model_validate(payment).model_copy(
            update={
                "charger_code": code,
                "station_address": address,
                "username": username,
            }
        )
        for payment, code, address, username in rows
    ]
