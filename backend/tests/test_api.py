import asyncio

from tests.conftest import login


async def _register(client, name):
    r = await client.post("/auth/register", json={"username": name, "password": "password123"})
    assert r.status_code == 201, r.text
    return await login(client, name, "password123")


async def _station(client, admin_h, prices=(1000,)):
    r = await client.post(
        "/stations",
        headers=admin_h,
        json={
            "station_name": "Trụ test",
            "location_name": "Hà Nội",
            "latitude": 21.0,
            "longitude": 105.8,
            "connectors": [{"price_per_kwh": p} for p in prices],
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


async def test_auth_flow(client):
    h = await _register(client, "alice")
    me = (await client.get("/users/me", headers=h)).json()
    assert me["username"] == "alice" and me["balance"] == 0 and me["is_admin"] is False

    dup = await client.post("/auth/register", json={"username": "alice", "password": "password123"})
    assert dup.status_code == 409
    bad = await client.post("/auth/login", data={"username": "alice", "password": "wrongpass"})
    assert bad.status_code == 401

    assert (await client.post("/auth/logout", headers=h)).status_code == 204
    assert (await client.get("/users/me", headers=h)).status_code == 401
    assert (await client.get("/users/me")).status_code == 401


async def test_permissions(client, admin_h):
    h = await _register(client, "bob")
    payload = {"station_name": "x", "location_name": "y", "latitude": 1, "longitude": 1}
    assert (await client.post("/stations", json=payload, headers=h)).status_code == 403
    assert (await client.get("/admin/stats", headers=h)).status_code == 403
    assert (await client.get("/admin/stats", headers=admin_h)).status_code == 200


async def test_station_crud_and_search(client, admin_h):
    s = await _station(client, admin_h, prices=(1000, 2000))
    assert len(s["connectors"]) == 2 and s["connectors"][0]["status"] == "Available"

    near = (await client.get("/stations", params={"lat": 21.0, "lng": 105.8, "radius_km": 1})).json()
    assert any(x["station_id"] == s["station_id"] and x["distance_km"] < 1 for x in near)
    far = (await client.get("/stations", params={"lat": 10.0, "lng": 106.0, "radius_km": 1})).json()
    assert all(x["station_id"] != s["station_id"] for x in far)

    r = await client.patch(f"/stations/{s['station_id']}", json={"station_name": "Mới"}, headers=admin_h)
    assert r.json()["station_name"] == "Mới"

    cid = s["connectors"][0]["connector_id"]
    r = await client.patch(f"/connectors/{cid}", json={"status": "Maintenance"}, headers=admin_h)
    assert r.json()["status"] == "Maintenance"
    r = await client.patch(f"/connectors/{cid}", json={"status": "Charging"}, headers=admin_h)
    assert r.status_code == 400

    assert (await client.delete(f"/stations/{s['station_id']}", headers=admin_h)).status_code == 204
    assert (await client.get(f"/stations/{s['station_id']}")).status_code == 404


async def test_charging_flow(client, admin_h):
    s = await _station(client, admin_h, prices=(1000, 1000))
    c1, c2 = (c["connector_id"] for c in s["connectors"])
    h = await _register(client, "carol")
    h2 = await _register(client, "dave")

    # Số dư 0 => không được sạc
    r = await client.post("/transactions/start", json={"connector_id": c1}, headers=h)
    assert r.status_code == 402

    r = await client.post("/users/me/topup", json={"amount": 500000}, headers=h)
    assert r.json()["balance"] == 500000
    await client.post("/users/me/topup", json={"amount": 500000}, headers=h2)

    r = await client.post("/transactions/start", json={"connector_id": c1}, headers=h)
    assert r.status_code == 201, r.text
    tx = r.json()
    assert tx["end_time"] is None

    # Súng bận / user đang có phiên khác
    assert (await client.post("/transactions/start", json={"connector_id": c1}, headers=h2)).status_code == 409
    assert (await client.post("/transactions/start", json={"connector_id": c2}, headers=h)).status_code == 409
    # Không sửa / xoá được súng đang sạc
    assert (await client.patch(f"/connectors/{c1}", json={"price_per_kwh": 1}, headers=admin_h)).status_code == 409
    assert (await client.get(f"/connectors/{c1}")).json()["status"] == "Charging"
    active = (await client.get("/transactions/me/active", headers=h)).json()
    assert active["transaction_id"] == tx["transaction_id"]
    assert active["station_name"] == "Trụ test" and active["username"] == "carol"
    assert active["price_per_kwh"] == 1000 and active["estimated_cost"] >= 0

    # Người khác không dừng được
    assert (await client.post(f"/transactions/{tx['transaction_id']}/stop", headers=h2)).status_code == 403

    await asyncio.sleep(1.1)
    r = await client.post(f"/transactions/{tx['transaction_id']}/stop", headers=h)
    assert r.status_code == 200, r.text
    done = r.json()
    assert done["end_time"] and done["energy_consumed"] > 0
    assert abs(done["total_cost"] - done["energy_consumed"] * 1000) < 0.01

    bal = (await client.get("/users/me", headers=h)).json()["balance"]
    assert abs(bal - (500000 - done["total_cost"])) < 0.01
    assert (await client.get(f"/connectors/{c1}")).json()["status"] == "Available"
    assert (await client.post(f"/transactions/{tx['transaction_id']}/stop", headers=h)).status_code == 409
    assert (await client.get("/transactions/me/active", headers=h)).json() is None

    mine = (await client.get("/transactions/me", headers=h)).json()
    assert len(mine) == 1
    assert (await client.get(f"/transactions/{tx['transaction_id']}", headers=h2)).status_code == 404
    assert (await client.get("/transactions", headers=h)).status_code == 403
    assert len((await client.get("/transactions", headers=admin_h, params={"user_id": mine[0]["user_id"]})).json()) == 1

    # Trạm đã có giao dịch => không xoá được
    assert (await client.delete(f"/stations/{s['station_id']}", headers=admin_h)).status_code == 409
