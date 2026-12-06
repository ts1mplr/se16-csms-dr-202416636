from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import get_current_admin
from ..models import (
    Charger,
    ChargingSession,
    Payment,
    Reservation,
    Station,
    User,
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


async def _chargers_of_station(db: AsyncSession, station_id: int) -> list[Charger]:
    return list(
        (
            await db.scalars(
                select(Charger).where(Charger.station_id == station_id).order_by(Charger.code)
            )
        ).all()
    )


async def _charger_out(db: AsyncSession, charger: Charger) -> ChargerOut:
    station = await db.get(Station, charger.station_id)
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
    sessions = await db.scalar(
        select(func.count())
        .select_from(ChargingSession)
        .where(ChargingSession.charger_id.in_(charger_ids))
    )
    reservations = await db.scalar(
        select(func.count())
        .select_from(Reservation)
        .where(Reservation.charger_id.in_(charger_ids))
    )
    return bool(sessions or reservations)


# --------------------------------- Overview --------------------------------
@router.get("/overview", response_model=OverviewOut)
async def overview(db: DbSession) -> OverviewOut:
    total_stations = await db.scalar(select(func.count()).select_from(Station)) or 0
    total_chargers = await db.scalar(select(func.count()).select_from(Charger)) or 0

    status_rows = (
        await db.execute(select(Charger.status, func.count()).group_by(Charger.status))
    ).all()
    status_counts = {row[0]: row[1] for row in status_rows}

    active_sessions = (
        await db.scalar(
            select(func.count())
            .select_from(ChargingSession)
            .where(ChargingSession.status == "charging")
        )
        or 0
    )
    completed_sessions = (
        await db.scalar(
            select(func.count())
            .select_from(ChargingSession)
            .where(ChargingSession.status == "completed")
        )
        or 0
    )
    booked_reservations = (
        await db.scalar(
            select(func.count())
            .select_from(Reservation)
            .where(Reservation.status == "booked")
        )
        or 0
    )
    revenue = await db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)))
    refunded = await db.scalar(
        select(func.coalesce(func.sum(Reservation.refund_amount), 0))
    )

    return OverviewOut(
        total_stations=total_stations,
        total_chargers=total_chargers,
        chargers_available=status_counts.get("available", 0),
        chargers_charging=status_counts.get("charging", 0),
        chargers_offline=status_counts.get("offline", 0),
        active_sessions=active_sessions,
        booked_reservations=booked_reservations,
        completed_sessions=completed_sessions,
        total_revenue=float(revenue or 0),
        total_refunded=float(refunded or 0),
    )


# --------------------------------- Stations --------------------------------
@router.get("/stations", response_model=list[StationOut])
async def list_stations(db: DbSession) -> list[StationOut]:
    stations = list((await db.scalars(select(Station).order_by(Station.address))).all())
    return [station_to_out(station, await _chargers_of_station(db, station.id)) for station in stations]


@router.get("/stations/{station_id}", response_model=StationDetailOut)
async def station_detail(station_id: int, db: DbSession) -> StationDetailOut:
    station = await db.get(Station, station_id)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")
    return await build_station_detail(db, station)


@router.post("/stations", response_model=StationOut, status_code=201)
async def create_station(payload: AdminStationIn, db: DbSession) -> StationOut:
    station = Station(
        address=payload.address,
        lat=payload.lat,
        lon=payload.lon,
        price_per_hour=money(payload.price_per_hour),
    )
    db.add(station)
    await db.commit()
    await db.refresh(station)
    return station_to_out(station, [])


@router.put("/stations/{station_id}", response_model=StationOut)
async def update_station(
    station_id: int, payload: AdminStationIn, db: DbSession
) -> StationOut:
    station = await db.get(Station, station_id, with_for_update=True)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")
    station.address = payload.address
    station.lat = payload.lat
    station.lon = payload.lon
    station.price_per_hour = money(payload.price_per_hour)
    await db.commit()
    await db.refresh(station)
    return station_to_out(station, await _chargers_of_station(db, station.id))


@router.delete("/stations/{station_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_station(station_id: int, db: DbSession) -> None:
    station = await db.get(Station, station_id)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")

    charger_ids = list(
        (await db.scalars(select(Charger.id).where(Charger.station_id == station_id))).all()
    )
    if await _has_history(db, charger_ids):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Trạm đã có lịch sử đặt chỗ/phiên sạc nên không thể xoá. "
            "Hãy chuyển các trụ sang offline nếu muốn ngừng phục vụ.",
        )

    await db.delete(station)
    await db.commit()


# --------------------------------- Chargers --------------------------------
@router.post("/stations/{station_id}/chargers", response_model=ChargerOut, status_code=201)
async def create_charger(
    station_id: int, payload: AdminChargerIn, db: DbSession
) -> ChargerOut:
    station = await db.get(Station, station_id, with_for_update=True)
    if station is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trạm sạc.")

    duplicated = await db.scalar(
        select(Charger.id).where(
            Charger.station_id == station_id, Charger.code == payload.code
        )
    )
    if duplicated is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Mã trụ đã tồn tại trong trạm này.")

    charger = Charger(station_id=station_id, code=payload.code, status="available")
    db.add(charger)
    await db.commit()
    await db.refresh(charger)
    return await _charger_out(db, charger)


@router.put("/chargers/{charger_id}", response_model=ChargerOut)
async def update_charger(
    charger_id: int, payload: AdminChargerIn, db: DbSession
) -> ChargerOut:
    charger = await db.get(Charger, charger_id, with_for_update=True)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")

    duplicated = await db.scalar(
        select(Charger.id).where(
            Charger.station_id == charger.station_id,
            Charger.code == payload.code,
            Charger.id != charger.id,
        )
    )
    if duplicated is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Mã trụ đã tồn tại trong trạm này.")

    charger.code = payload.code
    await db.commit()
    await db.refresh(charger)
    return await _charger_out(db, charger)


@router.delete("/chargers/{charger_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_charger(charger_id: int, db: DbSession) -> None:
    charger = await db.get(Charger, charger_id)
    if charger is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trụ sạc.")
    if await _has_history(db, [charger.id]):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Trụ đã có lịch sử đặt chỗ/phiên sạc nên không thể xoá. "
            "Hãy chuyển trụ sang offline thay vì xoá.",
        )
    await db.delete(charger)
    await db.commit()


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
    rows = (
        await db.execute(
            select(ChargingSession, Charger.code, Station.address, Station.price_per_hour)
            .join(Charger, Charger.id == ChargingSession.charger_id)
            .join(Station, Station.id == Charger.station_id)
            .order_by(ChargingSession.start_time.desc())
            .limit(min(max(limit, 1), 500))
        )
    ).all()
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
    rows = (
        await db.execute(
            select(Reservation, Charger.code, Station.address)
            .join(Charger, Charger.id == Reservation.charger_id)
            .join(Station, Station.id == Charger.station_id)
            .order_by(Reservation.start_time.desc())
            .limit(min(max(limit, 1), 500))
        )
    ).all()
    return [
        ReservationOut.model_validate(reservation).model_copy(
            update={"charger_code": code, "station_address": address}
        )
        for reservation, code, address in rows
    ]


@router.get("/payments", response_model=list[PaymentOut])
async def list_payments(db: DbSession, limit: int = 100) -> list[PaymentOut]:
    rows = (
        await db.execute(
            select(
                Payment,
                Charger.code,
                Station.address,
                User.username,
            )
            .join(ChargingSession, ChargingSession.id == Payment.session_id)
            .join(Charger, Charger.id == ChargingSession.charger_id)
            .join(Station, Station.id == Charger.station_id)
            .outerjoin(User, User.id == Payment.user_id)
            .order_by(Payment.paid_at.desc().nulls_last(), Payment.id.desc())
            .limit(min(max(limit, 1), 500))
        )
    ).all()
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
