"""Run inside the backend container. Each run owns a temporary PostgreSQL schema."""
import asyncio
from contextlib import ExitStack
from sqlalchemy import select, update
from app.models import User
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from uuid import uuid4

import httpx
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.core.config import settings
from app.db import get_db, transaction
from app.db.session import Base, IncompatibleSchemaError, validate_schema
from app.main import app
from app.routers.wallet import sign
from app.seed import seed_all
from app.services.session_events import subscribe_to_settlements
from app.services.ticker import synchronize


class Clock(datetime):
    now_at = datetime(2030, 1, 1, 8, tzinfo=timezone.utc)

    @classmethod
    def now(cls, tz=None):
        return cls.now_at


async def exercise(client, factory, settlements):
    async def call(path, actor=None, data=None, code=200):
        headers = {"Authorization": "Bearer " + actor} if actor else {}
        response = await client.request("GET" if data is None else "POST", "/api" + path,
                                        headers=headers, json=data)
        assert response.status_code == code, (path, response.status_code, response.text[:300])
        return response.json()

    async def login(name, password):
        return (await call("/auth/login", data=dict(username=name, password=password)))["access_token"]

    async def advance(seconds):
        Clock.now_at += timedelta(seconds=seconds)
        async with factory() as db:
            async with transaction(db):
                await synchronize(db)

    async def start(actor, charger, code=201):
        return await call("/sessions/start", actor, {"charger_id": charger}, code)

    async def stop(actor, session, code=200):
        return await call(f"/sessions/{session['id']}/stop", actor, {}, code)

    async def reserve(actor, charger, minutes, duration=60, code=201):
        at = Clock.now_at + timedelta(minutes=minutes)
        return await call("/reservations", actor, dict(charger_id=charger,
            start_time=at.isoformat(), end_time=(at + timedelta(minutes=duration)).isoformat()), code)

    async def balance(actor):
        return (await call("/auth/me", actor))["balance"]

    admin = await login(settings.admin_username, settings.admin_password)
    a = await login(settings.demo_username, settings.demo_password)
    async def register_driver():
        return (await call("/auth/register", data=dict(
            username="test_" + uuid4().hex, password=uuid4().hex,
        ), code=201))["access_token"]

    b = await register_driver()
    empty = await register_driver()
    order = await call("/wallet/topup", b, {"amount": 500000})
    ref = order["reference"]
    await call("/wallet/webhook", data=dict(
        reference=ref, amount=500000, status="success",
        signature=sign(f"{ref}:500000:success"),
    ))
    stations = await call("/stations")
    station = next(s for s in stations if s["price_per_hour"] == 40000)
    detail = await call(f"/stations/{station['id']}")
    x, y = [c["id"] for c in detail["chargers"]][:2]
    await start(None, x, 401)
    await start(empty, x, 402)
    await reserve(empty, x, 120, code=402)
    await reserve(a, x, 30, code=400)
    await reserve(a, x, 120, 14, 400)
    now = Clock.now_at
    Clock.now_at += timedelta(seconds=2)
    boundary = now + timedelta(hours=1)
    await call("/reservations", a, dict(charger_id=x, start_time=boundary.isoformat(),
               end_time=(boundary + timedelta(hours=1)).isoformat()), 400)
    Clock.now_at = now
    print("TC01, TC02, TC06: station, login, funding, booking limits")

    async def race(path, payloads):
        responses = await asyncio.gather(*(client.post("/api/" + path, json=data,
            headers={"Authorization": "Bearer " + token}) for token, data in payloads))
        assert sorted(r.status_code for r in responses) == [201, 409], [r.text for r in responses]
        return next((token, res.json()) for (token, _), res in zip(payloads, responses) if res.status_code == 201)

    at = Clock.now_at + timedelta(hours=2)
    slot = dict(charger_id=x, start_time=at.isoformat(), end_time=(at+timedelta(hours=1)).isoformat())
    before = await balance(a) + await balance(b)
    owner, booking = await race("reservations", [(a, slot), (b, slot)])
    assert await balance(a) + await balance(b) == before - 40000
    await call(f"/reservations/{booking['id']}/cancel", b if owner == a else a, {}, 404)
    await reserve(owner, y, 179, code=409)
    adjacent = await reserve(owner, y, 180)
    await call(f"/reservations/{adjacent['id']}/cancel", owner, {})
    await advance(3600)
    cancelled = await call(f"/reservations/{booking['id']}/cancel", owner, {})
    assert cancelled["refund_amount"] == 40000
    await call(f"/reservations/{booking['id']}/cancel", owner, {})
    assert await balance(a) + await balance(b) == before
    late = await reserve(a, x, 60)
    await advance(60)
    assert (await call(f"/reservations/{late['id']}/cancel", a, {}))["refund_amount"] == 20000
    _, running = await race("sessions/start", [(a, {"charger_id": c}) for c in [x,y]])
    await stop(b, running, 403)
    await stop(a, running)
    winner, same = await race("sessions/start", [(a, {"charger_id": x}), (b, {"charger_id": x})])
    await stop(winner, same)
    print("TC03–05, TC07, TC17: concurrency, adjacency, both cancellation rates, ownership")

    await reserve(b, x, 60)
    await advance(3000)
    direct = await start(a, x)
    await advance(603)
    receipt = await stop(a, direct)
    assert receipt["processed_at"] != receipt["end_time"]
    assert receipt["total_amount"] == 6667 and receipt["paid_seconds"] == 600
    await start(a, x, 409)
    held = await call(f"/stations/{station['id']}")
    assert held["station"]["available_count"] == len(detail["chargers"]) - 1
    await advance(3600)
    assert (await call("/reservations/me", b))[0]["status"] == "no_show"
    await reserve(a, x, 60)
    await reserve(b, x, 210)
    await advance(3600)
    overtime = await start(a, x)
    await advance(9003)
    receipt = await stop(a, overtime)
    assert receipt["paid_seconds"] == 9000 and receipt["total_amount"] == 100000
    assert receipt["reason"] == "handover"
    await advance(3600)
    print("TC08–10: short gap, exact cutoff, overtime, no-show")

    order = await call("/wallet/topup", empty, {"amount": 400000})
    ref = order["reference"]
    result = dict(reference=ref, amount=400000, status="success", signature="invalid")
    await call("/wallet/webhook", data=result, code=403)
    assert await balance(empty) == 0
    result["signature"] = sign(f"{ref}:400000:success")
    await asyncio.gather(*(call("/wallet/webhook", data=result) for _ in range(2)))
    assert await balance(empty) == 400000
    long_session = await start(empty, x)
    await advance(36000)
    receipt = await stop(empty, long_session)
    assert receipt["earned_bonus"] == 7200 and await balance(empty) == 0
    assert await stop(empty, long_session) == receipt
    bonus = await start(empty, x)
    await advance(7202)
    assert (await stop(empty, bonus))["used_bonus"] == 7200
    assert (await call("/rewards/me", empty))["bonus_seconds"] == 0
    print("TC11–14: bonus-only, multiple milestones, duplicate settlement and webhook")

    async def prepare(bonus_minutes, progress_minutes):
        async with factory.begin() as db:
            await db.execute(update(User).where(User.username == settings.demo_username)
                             .values(bonus_seconds=bonus_minutes * 60, paid_seconds=progress_minutes * 60))

    await prepare(0, 240)
    eight = await start(a, x)
    await advance(28800)
    assert (await stop(a, eight))["earned_bonus"] == 7200
    assert (await call("/rewards/me", a))["paid_seconds"] == 7200
    await prepare(30, 270)
    before = await balance(a)
    await reserve(a, x, 60, 120)
    assert await balance(a) == before - 80000
    await advance(3600)
    lan = await start(a, x)
    await advance(5400)
    first, second = await asyncio.gather(stop(a, lan), stop(a, lan))
    assert first == second and first["refund_amount"] == 40000 and await balance(a) == before - 40000
    assert await call("/rewards/me", a) == dict(bonus_seconds=3600, paid_seconds=1800)
    await prepare(30, 270)
    original = await balance(a)
    rewards = await call("/rewards/me", a)
    await reserve(a, x, 60, 120)
    await reserve(a, x, 180)
    await reserve(b, x, 240)
    await advance(3600)
    interrupted = await start(a, x)
    await advance(3000)
    for state in ["offline", "offline"]:
        await call(f"/admin/chargers/{x}/status", admin, {"status": state})
    assert (await stop(a, interrupted))["reason"] == "fault"
    assert await balance(a) == original and await call("/rewards/me", a) == rewards
    await start(a, x, 409)
    response = await client.patch(f"/api/chargers/{x}", json={"status": "available", "reason": "OK"},
                                  headers={"Authorization": "Bearer " + admin})
    assert response.json()["charger"]["status_reason"] == "OK"
    for actor in (a, b, empty):
        movements = await call("/wallet/payments", actor)
        successful_movements = sum(row["amount"] for row in movements if row["status"] == "success")
        assert successful_movements == await balance(actor), movements
    assert await call("/admin/payments", admin)
    assert await call("/sessions/me", a)
    print("TC15–16: incident, full restoration and reopening")

    reasons = {event.session_id: event.reason for event in settlements}
    assert len(reasons) == len(settlements)
    assert reasons[running["id"]] == "manual"
    assert reasons[overtime["id"]] == "handover"
    assert reasons[long_session["id"]] == "funds"
    assert reasons[lan["id"]] == "manual"
    assert reasons[interrupted["id"]] == "fault"
    print(f"Observer OK: {len(settlements)} committed settlements, no duplicates")


async def main():
    schema = "test_" + uuid4().hex
    engine = create_async_engine(settings.database_url,
        connect_args={"server_settings": {"search_path": schema + ",public"}})
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def scoped():
        async with factory() as db:
            yield db

    async with engine.begin() as conn:
        await conn.exec_driver_sql("CREATE SCHEMA " + schema)
        await conn.exec_driver_sql(f"CREATE TABLE {schema}.sessions (id BIGINT PRIMARY KEY)")
        try:
            await conn.run_sync(validate_schema)
        except IncompatibleSchemaError as exc:
            assert "sessions.processed_at" in str(exc)
        else:
            raise AssertionError("Expected legacy schema to be rejected")
        await conn.exec_driver_sql(f"DROP TABLE {schema}.sessions")
        print("Schema guard OK: missing sessions.processed_at rejected")
        await conn.run_sync(Base.metadata.create_all, checkfirst=False)
        await conn.run_sync(validate_schema)
    try:
        async with factory() as db:
            await seed_all(db)
            await seed_all(db)
            accounts = (await db.execute(select(User.username, User.is_admin))).all()
            assert sorted(accounts) == sorted([
                (settings.admin_username, True), (settings.demo_username, False),
            ])
            print("Seed OK: only admin and demo accounts, idempotent")
        app.dependency_overrides[get_db] = scoped
        with ExitStack() as stack:
            settlements = []
            stack.callback(subscribe_to_settlements(settlements.append))
            for module in ("session_service", "reservation_service", "ticker", "charger_service", "station_service"):
                stack.enter_context(patch("app.services." + module + ".datetime", Clock))
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                await exercise(client, factory, settlements)
    finally:
        app.dependency_overrides.clear()
        async with engine.begin() as conn:
            await conn.exec_driver_sql("DROP SCHEMA " + schema + " CASCADE")
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
