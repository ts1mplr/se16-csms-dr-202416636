from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import get_current_admin
from ..models import Charger
from ..repositories import (
    ChargerRepository,
    PaymentRepository,
    ReservationRepository,
    SessionRepository,
    StationRepository,
)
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
from ..services import charger_service
from ..services.pricing import money
from .stations import build_station_detail, station_to_out

router = APIRouter(
    prefix="/api/admin",
    tags=["admin"],
    dependencies=[Depends(get_current_admin)],
)

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def _charger_out(db: AsyncSession, charger: Charger) -> ChargerOut:
    station = await StationRepository(db).get_by_id(charger.station_id)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm của trụ sạc.")
    detail = await build_station_detail(db, station)
    for item in detail.chargers:
        if item.id == charger.id:
            return item
    raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")


async def _has_history(db: AsyncSession, charger_ids: list[int]) -> bool:
    if not charger_ids:
        return False
    sessions = await SessionRepository(db).count_for_chargers(charger_ids)
    reservations = await ReservationRepository(db).count_for_chargers(charger_ids)
    return bool(sessions or reservations)


# --------------------------------- Overview --------------------------------
@router.get("/overview", response_model=OverviewOut)
async def overview(db: DbSession) -> OverviewOut:
    station_repo = StationRepository(db)
    charger_repo = ChargerRepository(db)
    session_repo = SessionRepository(db)
    reservation_repo = ReservationRepository(db)
    payment_repo = PaymentRepository(db)

    total_stations = await station_repo.count_all()
    total_chargers = await charger_repo.count_all()
    status_counts = await charger_repo.count_by_status()

    active_sessions = await session_repo.count_by_status("charging")
    completed_sessions = await session_repo.count_by_status("completed")
    booked_reservations = await reservation_repo.count_booked()
    revenue = await payment_repo.sum_revenue()
    refunded = await reservation_repo.sum_refunded()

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
async def list_stations(db: DbSession) -> list[StationOut]:
    stations = await StationRepository(db).list_all_ordered()
    charger_repo = ChargerRepository(db)
    chargers = await charger_repo.list_by_station_ids([s.id for s in stations])
    by_station: dict[int, list[Charger]] = {}
    for charger in chargers:
        by_station.setdefault(charger.station_id, []).append(charger)
    return [station_to_out(station, by_station.get(station.id, [])) for station in stations]


@router.get("/stations/{station_id}", response_model=StationDetailOut)
async def station_detail(station_id: int, db: DbSession) -> StationDetailOut:
    station = await StationRepository(db).get_by_id(station_id)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")
    return await build_station_detail(db, station)


@router.post("/stations", response_model=StationOut, status_code=201)
async def create_station(payload: AdminStationIn, db: DbSession) -> StationOut:
    station_repo = StationRepository(db)
    station = station_repo.create(
        address=payload.address,
        lat=payload.lat,
        lon=payload.lon,
        price_per_hour=money(payload.price_per_hour),
    )
    await station_repo.commit()
    await station_repo.refresh(station)
    return station_to_out(station, [])


@router.put("/stations/{station_id}", response_model=StationOut)
async def update_station(
    station_id: int, payload: AdminStationIn, db: DbSession
) -> StationOut:
    station_repo = StationRepository(db)
    station = await station_repo.get_by_id(station_id, for_update=True)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")
    station.address = payload.address
    station.lat = payload.lat
    station.lon = payload.lon
    station.price_per_hour = money(payload.price_per_hour)
    await station_repo.commit()
    await station_repo.refresh(station)
    chargers = await ChargerRepository(db).list_by_station(station.id)
    return station_to_out(station, chargers)


@router.delete("/stations/{station_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_station(station_id: int, db: DbSession) -> None:
    station_repo = StationRepository(db)
    station = await station_repo.get_by_id(station_id)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")

    charger_ids = await ChargerRepository(db).list_ids_by_station(station_id)
    if await _has_history(db, charger_ids):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Trạm đã có lịch sử đặt chỗ/phiên sạc nên không thể xoá. "
            "Hãy chuyển các trụ sang offline nếu muốn ngừng phục vụ.",
        )

    await station_repo.delete(station)
    await station_repo.commit()


# --------------------------------- Chargers --------------------------------
@router.post("/stations/{station_id}/chargers", response_model=ChargerOut, status_code=201)
async def create_charger(
    station_id: int, payload: AdminChargerIn, db: DbSession
) -> ChargerOut:
    station = await StationRepository(db).get_by_id(station_id, for_update=True)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")

    charger_repo = ChargerRepository(db)
    if await charger_repo.exists_code_in_station(station_id, payload.code):
        raise HTTPException(status.HTTP_409_CONFLICT, "Mã trụ đã tồn tại trong trạm này.")

    charger = charger_repo.create(
        station_id=station_id, code=payload.code, status="available"
    )
    await charger_repo.commit()
    await charger_repo.refresh(charger)
    return await _charger_out(db, charger)


@router.put("/chargers/{charger_id}", response_model=ChargerOut)
async def update_charger(
    charger_id: int, payload: AdminChargerIn, db: DbSession
) -> ChargerOut:
    charger_repo = ChargerRepository(db)
    charger = await charger_repo.get_by_id(charger_id, for_update=True)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")

    if await charger_repo.exists_code_in_station(
        charger.station_id, payload.code, exclude_charger_id=charger.id
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, "Mã trụ đã tồn tại trong trạm này.")

    charger.code = payload.code
    await charger_repo.commit()
    await charger_repo.refresh(charger)
    return await _charger_out(db, charger)


@router.delete("/chargers/{charger_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_charger(charger_id: int, db: DbSession) -> None:
    charger_repo = ChargerRepository(db)
    charger = await charger_repo.get_by_id(charger_id)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")
    if await _has_history(db, [charger.id]):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Trụ đã có lịch sử đặt chỗ/phiên sạc nên không thể xoá. "
            "Hãy chuyển trụ sang offline thay vì xoá.",
        )
    await charger_repo.delete(charger)
    await charger_repo.commit()


@router.post("/chargers/{charger_id}/status", response_model=dict[str, Any])
async def change_charger_status(
    charger_id: int, payload: ChargerStatusIn, db: DbSession
) -> dict[str, Any]:
    if payload.status == "offline":
        charger, stopped, refunded = await charger_service.set_offline(db, charger_id)
    else:
        charger = await charger_service.set_available(db, charger_id)
        stopped, refunded = 0, 0

    return {
        "charger": (await _charger_out(db, charger)).model_dump(),
        "stopped_sessions": stopped,
        "refunded_reservations": refunded,
    }


# --------------------------------- History ---------------------------------
@router.get("/sessions", response_model=list[SessionOut])
async def list_sessions(db: DbSession, limit: int = 100) -> list[SessionOut]:
    rows = await SessionRepository(db).list_all_with_details(min(max(limit, 1), 500))
    return [
        SessionOut.model_validate(session).model_copy(
            update={
                "charger_code": code,
                "station_address": address,
                "price_per_hour": float(price),
            }
        )
        for session, code, address, price in rows
    ]


@router.get("/reservations", response_model=list[ReservationOut])
async def list_reservations(db: DbSession, limit: int = 100) -> list[ReservationOut]:
    rows = await ReservationRepository(db).list_all_with_details(min(max(limit, 1), 500))
    return [
        ReservationOut.model_validate(reservation).model_copy(
            update={"charger_code": code, "station_address": address}
        )
        for reservation, code, address in rows
    ]


@router.get("/payments", response_model=list[PaymentOut])
async def list_payments(db: DbSession, limit: int = 100) -> list[PaymentOut]:
    rows = await PaymentRepository(db).list_all_with_details(min(max(limit, 1), 500))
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
