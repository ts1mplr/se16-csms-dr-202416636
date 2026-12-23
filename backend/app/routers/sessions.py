"""Router phiên sạc thời gian thực: bắt đầu, kết thúc, tra cứu."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from ..db import queries
from ..deps import CurrentUser, DbSession, ResourceId
from ..models import ChargingSession
from ..schemas import SessionOut, SessionStartIn
from ..services import session_service

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


async def _to_out(db: DbSession, session: ChargingSession) -> SessionOut:
    info = await queries.chargers.get_charger_with_station(db, session.charger_id)
    reserved = await session_service.booking(db, session)
    deadline = deadline_reason = None
    if session.status == "charging":
        account = await queries.users.get_user(db, session.user_id)
        deadline, deadline_reason = await session_service.limit(db, session, account)
    return SessionOut.model_validate(session).model_copy(
        update={
            "deposit_amount": float(reserved.deposit_amount) if reserved else 0,
            "deadline": deadline,
            "deadline_reason": deadline_reason,
            "charger_code": info[0] if info else None,
            "station_address": info[1] if info else None,
            "price_per_hour": float(session.price_per_hour),
            "station_id": info[3] if info else None,
        }
    )


@router.post("/start", response_model=SessionOut, status_code=201)
async def start_session(
    payload: SessionStartIn, db: DbSession, current_user: CurrentUser
) -> SessionOut:
    session = await session_service.start_session(
        db, payload.charger_id, current_user
    )
    return await _to_out(db, session)


@router.post("/{session_id}/stop", response_model=SessionOut)
async def stop_session(
    session_id: ResourceId,
    db: DbSession,
    current_user: CurrentUser,
) -> SessionOut:
    session = await session_service.stop_session(
        db, session_id, current_user
    )
    return await _to_out(db, session)


@router.get("/active", response_model=SessionOut | None)
async def active_session(
    db: DbSession, current_user: CurrentUser,
    charger_id: Annotated[int, Query(gt=0, le=2**63 - 1)],
) -> SessionOut | None:
    session = await queries.sessions.get_active_by_charger(db, charger_id)
    if session is None or session.user_id != current_user.id:
        return None
    return await _to_out(db, session)


@router.get("/me", response_model=list[SessionOut])
async def my_sessions(db: DbSession, current_user: CurrentUser) -> list[SessionOut]:
    rows = await queries.sessions.list_user_sessions_with_details(db, current_user.id)
    return [
        (await _to_out(db, session)) if session.status == "charging" else SessionOut.model_validate(session).model_copy(
            update={
                "charger_code": code,
                "station_address": address,
                "price_per_hour": float(session.price_per_hour),
                "station_id": station_id,
                "deposit_amount": float(deposit or 0),
            }
        )
        for session, code, address, deposit, station_id in rows
    ]


@router.get("/{session_id}", response_model=SessionOut)
async def session_detail(session_id: ResourceId, db: DbSession, current_user: CurrentUser) -> SessionOut:
    session = await queries.sessions.get_session(db, session_id)
    if session is None or session.user_id != current_user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy phiên sạc.")
    return await _to_out(db, session)
