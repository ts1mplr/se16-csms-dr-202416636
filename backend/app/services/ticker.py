"""Tác vụ nền thời gian thực (ticker) — thay cho Spring ``@Scheduled``.

Chạy trong ``lifespan`` của FastAPI bằng ``asyncio.create_task``; mỗi chu kỳ mở
một ``AsyncSession`` riêng và bọc toàn bộ trong ``transaction(db)``.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.config import settings
from ..db import AsyncSessionLocal, queries, transaction
from ..models import Charger
from .charger_service import reconcile_charger
from ..db.queries.coordination import acquire
from .session_service import settle_session, limit

logger = logging.getLogger(__name__)

async def synchronize(db):
    """Resolve overdue events before changing funds or bookings."""
    await acquire(db)
    now = datetime.now(timezone.utc)
    for session in await queries.sessions.list_charging(db):
        account = await queries.users.get_user(db, session.user_id)
        cutoff, _ = await limit(db, session, account)
        if now >= cutoff:
            charger = await db.scalar(select(Charger).where(Charger.id == session.charger_id).with_for_update())
            await settle_session(db, charger, session, cutoff)
    for reserved in await queries.reservations.list_expired_booked(db, now, for_update=True):
        active = await queries.sessions.get_active_by_charger(db, reserved.charger_id)
        if not active or active.reservation_id != reserved.id:
            reserved.status = "no_show"
    await db.flush()


async def run_cycle():
    async with AsyncSessionLocal() as db:
        async with transaction(db):
            await synchronize(db)


async def ticker_loop(stop_event: asyncio.Event) -> None:
    logger.info(
        "Background ticker khởi động (chu kỳ %ss)", settings.tick_interval_seconds
    )
    while not stop_event.is_set():
        try:
            await run_cycle()
        except Exception:
            logger.exception("Không thể cập nhật phiên, sẽ thử lại ở chu kỳ tiếp theo")
        try:
            await asyncio.wait_for(
                stop_event.wait(), timeout=settings.tick_interval_seconds
            )
        except asyncio.TimeoutError:
            continue
    logger.info("Background ticker đã dừng")
