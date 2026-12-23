"""Router đặt trước khung giờ: tạo, xem và huỷ lịch."""

from fastapi import APIRouter

from ..db import queries
from ..deps import CurrentUser, DbSession, ResourceId
from ..models import Reservation
from ..schemas import ReservationCreateIn, ReservationOut
from ..services import reservation_service

router = APIRouter(prefix="/api/reservations", tags=["reservations"])


async def _to_out(db: DbSession, reservation: Reservation) -> ReservationOut:
    info = await queries.chargers.get_charger_with_station(db, reservation.charger_id)
    return ReservationOut.model_validate(reservation).model_copy(
        update={
            "charger_code": info[0] if info else None,
            "station_address": info[1] if info else None,
        }
    )


@router.post("", response_model=ReservationOut, status_code=201)
async def create_reservation(
    payload: ReservationCreateIn, db: DbSession, current_user: CurrentUser
) -> ReservationOut:
    reservation, _balance = await reservation_service.create_reservation(
        db,
        current_user,
        payload.charger_id,
        payload.start_time,
        payload.end_time,
    )
    return await _to_out(db, reservation)


@router.get("/me", response_model=list[ReservationOut])
async def my_reservations(
    db: DbSession, current_user: CurrentUser
) -> list[ReservationOut]:
    rows = await queries.reservations.list_user_reservations_with_details(
        db, current_user.id
    )
    return [
        ReservationOut.model_validate(reservation).model_copy(
            update={"charger_code": code, "station_address": address}
        )
        for reservation, code, address in rows
    ]


@router.post("/{reservation_id}/cancel", response_model=ReservationOut)
async def cancel_reservation(
    reservation_id: ResourceId, db: DbSession, current_user: CurrentUser
) -> ReservationOut:
    reservation, _balance = await reservation_service.cancel_reservation(
        db, current_user, reservation_id
    )
    return await _to_out(db, reservation)
