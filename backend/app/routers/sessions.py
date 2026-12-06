from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import get_current_user, get_optional_user, utcnow
from ..models import Charger, ChargingSession, Station, User
from ..schemas import SessionOut, SessionStartIn
from ..services import lookups, session_service

router = APIRouter(prefix="/api/sessions", tags=["sessions"])

DbSession = Annotated[AsyncSession, Depends(get_db)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]
CurrentUser = Annotated[User, Depends(get_current_user)]


async def _to_out(db: AsyncSession, session: ChargingSession) -> SessionOut:
    row = (
        await db.execute(
            select(
                Charger.code,
                Station.address,
                Station.price_per_hour,
                Charger.station_id,
            )
            .join(Station, Station.id == Charger.station_id)
            .where(Charger.id == session.charger_id)
        )
    ).first()
    return SessionOut.model_validate(session).model_copy(
        update={
            "charger_code": row[0] if row else None,
            "station_address": row[1] if row else None,
            "price_per_hour": float(row[2]) if row else None,
            "station_id": row[3] if row else None,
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
    session = await lookups.get_charging_session(db, charger_id)
    if session is None:
        return None
    return await _to_out(db, session)


@router.get("/me", response_model=list[SessionOut])
async def my_sessions(db: DbSession, current_user: CurrentUser) -> list[SessionOut]:
    rows = (
        await db.execute(
            select(
                ChargingSession,
                Charger.code,
                Station.address,
                Station.price_per_hour,
                Charger.station_id,
            )
            .join(Charger, Charger.id == ChargingSession.charger_id)
            .join(Station, Station.id == Charger.station_id)
            .where(ChargingSession.user_id == current_user.id)
            .order_by(ChargingSession.start_time.desc())
        )
    ).all()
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
    from fastapi import HTTPException, status

    session = await db.get(ChargingSession, session_id)
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy phiên sạc.")
    return await _to_out(db, session)
