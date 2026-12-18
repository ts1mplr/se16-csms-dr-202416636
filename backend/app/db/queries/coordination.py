"""Serialize short dev mutations across API workers and the timer."""
from sqlalchemy import select, func
from ...models import ChargingSession


async def acquire(db):
    await db.execute(select(func.pg_advisory_xact_lock(745201)))
    # Authentication can have loaded a balance before another request committed.
    for entity in list(db.identity_map.values()):
        await db.refresh(entity)


async def active_for_user(db, user_id):
    return await db.scalar(select(ChargingSession).where(
        ChargingSession.user_id == user_id, ChargingSession.status == "charging"
    ))
