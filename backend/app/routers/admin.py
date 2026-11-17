from fastapi import APIRouter
from sqlalchemy import func, select

from app.deps import DB, AdminUser
from app.models import ChargingStation, Connector, Transaction, User
from app.schemas import AdminStats

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/stats", response_model=AdminStats)
async def stats(_: AdminUser, db: DB):
    total_users = await db.scalar(select(func.count(User.user_id)))
    total_stations = await db.scalar(select(func.count(ChargingStation.station_id)))
    rows = await db.execute(select(Connector.status, func.count()).group_by(Connector.status))
    by_status = {"Available": 0, "Charging": 0, "Maintenance": 0}
    for st, n in rows:
        by_status[st.value] = n
    total_tx = await db.scalar(select(func.count(Transaction.transaction_id)))
    active_tx = await db.scalar(
        select(func.count(Transaction.transaction_id)).where(Transaction.end_time.is_(None))
    )
    energy, revenue = (
        await db.execute(
            select(
                func.coalesce(func.sum(Transaction.energy_consumed), 0),
                func.coalesce(func.sum(Transaction.total_cost), 0),
            )
        )
    ).one()
    return AdminStats(
        total_users=total_users or 0,
        total_stations=total_stations or 0,
        connectors_by_status=by_status,
        total_transactions=total_tx or 0,
        active_transactions=active_tx or 0,
        total_energy_kwh=float(energy),
        total_revenue=float(revenue),
    )
