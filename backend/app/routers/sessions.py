"""Router phiên sạc thời gian thực: bắt đầu, kết thúc, tra cứu (UC-05..UC-08)."""

from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Query, status

from ..db import queries
from ..deps import CurrentUser, DbSession, OptionalUser
from ..models import ChargingSession
from ..schemas import SessionOut, SessionStartIn
from ..services import session_service

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


async def _to_out(db: DbSession, session: ChargingSession) -> SessionOut:
    info = await queries.chargers.get_charger_with_station(db, session.charger_id)
    return SessionOut.model_validate(session).model_copy(
        update={
            "charger_code": info[0] if info else None,
            "station_address": info[1] if info else None,
            "price_per_hour": float(info[2]) if info else None,
            "station_id": info[3] if info else None,
        }
    )


@router.post("/start", response_model=SessionOut, status_code=201)
async def start_session(
    payload: SessionStartIn, db: DbSession, current_user: OptionalUser
) -> SessionOut:
    session, guest_token, _price = await session_service.start_session(
        db, payload.charger_id, current_user
    )
    return (await _to_out(db, session)).model_copy(update={"guest_token": guest_token})


@router.post("/{session_id}/stop", response_model=SessionOut)
async def stop_session(
    session_id: int,
    db: DbSession,
    current_user: OptionalUser,
    x_guest_token: Annotated[str | None, Header(alias="X-Guest-Token")] = None,
) -> SessionOut:
    session, _payment = await session_service.stop_session(
        db, session_id, current_user, x_guest_token
    )
    return await _to_out(db, session)


@router.get("/active", response_model=SessionOut | None)
async def active_session(
    db: DbSession,
    charger_id: Annotated[int, Query(gt=0)],
) -> SessionOut | None:
    session = await queries.sessions.get_active_by_charger(db, charger_id)
    if session is None:
        return None
    return await _to_out(db, session)


@router.get("/me", response_model=list[SessionOut])
async def my_sessions(db: DbSession, current_user: CurrentUser) -> list[SessionOut]:
    rows = await queries.sessions.list_user_sessions_with_details(db, current_user.id)
    return [
        SessionOut.model_validate(session).model_copy(
            update={
                "charger_code": code,
                "station_address": address,
                "price_per_hour": float(price),
                "station_id": station_id,
            }
        )
        for session, code, address, price, station_id in rows
    ]


@router.get("/{session_id}", response_model=SessionOut)
async def session_detail(session_id: int, db: DbSession) -> SessionOut:
    session = await queries.sessions.get_session(db, session_id)
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy phiên sạc.")
    return await _to_out(db, session)
