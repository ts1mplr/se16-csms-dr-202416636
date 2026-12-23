"""UC04–05. Shared charging limits and atomic settlement."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException

from ..db import queries, transaction
from ..db.queries.coordination import active_for_user
from ..db.transaction import after_commit
from .pricing import money
from .session_events import SessionSettled, notify_settlement


async def get_price_per_hour(db, charger):
    return await queries.chargers.get_station_price(db, charger.station_id)


async def booking(db, session):
    if session.reservation_id is not None:
        return await queries.reservations.get_reservation(db, session.reservation_id)


async def limit(db, session, account):
    reserved = await booking(db, session)
    funds = account.balance + (reserved.deposit_amount if reserved else 0)
    seconds = account.bonus_seconds + funds * 3600 / session.price_per_hour
    # Bound timestamps to the representable calendar for unusually low rates.
    seconds = min(seconds, (datetime.max.replace(tzinfo=timezone.utc) - session.start_time).days * 86400)
    cutoff = session.start_time + timedelta(seconds=float(seconds))
    upcoming = await queries.reservations.get_next_booked(db, session.charger_id, session.start_time)
    if upcoming and upcoming.start_time <= cutoff:
        return upcoming.start_time, "handover"
    return cutoff, "funds"


def usage(session, account, end):
    elapsed = max(0, int((end - session.start_time).total_seconds()))
    used = min(elapsed, account.bonus_seconds)
    paid = elapsed - used
    return used, paid, money(session.price_per_hour * paid / 3600)


async def committed_cost(db, account, now):
    session = await active_for_user(db, account.id)
    if not session:
        return 0
    reserved = await booking(db, session)
    fee = usage(session, account, now)[2]
    return max(0, fee - (reserved.deposit_amount if reserved else 0))


async def start_session(db, charger_id, user):
    from .ticker import synchronize
    await synchronize(db)
    charger = await queries.chargers.get_charger(db, charger_id, for_update=True)
    if not charger:
        raise HTTPException(404, "Không tìm thấy trụ.")
    if await active_for_user(db, user.id):
        raise HTTPException(409, "Bạn đang có phiên sạc khác.")
    if charger.status == "offline":
        raise HTTPException(409, "Trụ đang bảo trì hoặc gặp sự cố.")
    if charger.status != "available":
        raise HTTPException(409, "Trụ đang được người khác sử dụng.")
    now = datetime.now(timezone.utc)
    reserved = await queries.reservations.get_reservation_in_window(db, charger_id, now)
    if reserved and reserved.user_id != user.id:
        raise HTTPException(409, "Trụ đang được giữ cho người khác.")
    if not (user.balance or user.bonus_seconds or (reserved and reserved.deposit_amount)):
        raise HTTPException(402, "Bạn đã hết cả tiền và thời gian thưởng.")
    price = reserved.price_per_hour if reserved else await get_price_per_hour(db, charger)
    async with transaction(db):
        session = await queries.sessions.create_session(
            db, charger_id, now, user_id=user.id, price_per_hour=price,
            reservation_id=reserved.id if reserved else None,
        )
        charger.status = "charging"
    return session


async def stop_session(db, session_id, user):
    from .ticker import synchronize
    await synchronize(db)
    session = await queries.sessions.get_session(db, session_id, for_update=True)
    if not session:
        raise HTTPException(404, "Không tìm thấy phiên.")
    if session.user_id != user.id:
        raise HTTPException(403, "Phiên thuộc tài khoản khác.")
    async with transaction(db):
        if session.status == "charging":
            charger = await queries.chargers.get_charger(db, session.charger_id, for_update=True)
            await settle_session(db, charger, session, datetime.now(timezone.utc))
    return session


async def settle_session(db, charger, session, ended_at, *, free_of_charge=False):
    if session.status != "charging":
        return
    account = await queries.users.get_user(db, session.user_id, for_update=True)
    reserved = await booking(db, session)
    deposit = reserved.deposit_amount if reserved else Decimal(0)
    cutoff, reason = await limit(db, session, account)
    if ended_at >= cutoff:
        ended_at = cutoff
        free_of_charge = False
    else:
        reason = "fault" if free_of_charge else "manual"
    fee = Decimal(0)
    if not free_of_charge:
        used, paid, fee = usage(session, account, ended_at)
        if reason == "funds":
            fee = account.balance + deposit
        milestones, account.paid_seconds = divmod(account.paid_seconds + paid, 18000)
        session.used_bonus = used
        session.paid_seconds = paid
        session.earned_bonus = milestones * 3600
        account.bonus_seconds += session.earned_bonus - used
    session.processed_at = datetime.now(timezone.utc)
    session.end_time = ended_at
    session.reason = reason
    session.status = "completed"
    session.total_amount = fee
    difference = deposit - fee
    session.refund_amount = max(0, difference)
    if reserved:
        reserved.status = "closed"
        reserved.refund_amount = max(0, difference)
    if difference:
        queries.payments.record(
            db, account, "refund" if difference > 0 else "charge", difference,
            session_id=session.id, reservation_id=session.reservation_id,
        )
    charger.status = "available"
    await db.flush()
    event = SessionSettled(session.id, charger.id, reason, ended_at)
    after_commit(db, lambda: notify_settlement(event))
