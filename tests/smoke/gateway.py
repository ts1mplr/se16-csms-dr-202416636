"""Integration through Nginx, backend, PostgreSQL and the standalone simulator."""
from uuid import uuid4
from urllib.parse import urlsplit

import httpx

with httpx.Client(base_url="http://frontend/api/", timeout=15) as client:
    assert client.get("http://frontend/").raise_for_status().text
    stations = client.get("stations").raise_for_status().json()
    last = stations[-1]
    nearest = client.get("stations", params={k: last[k] for k in ("lat", "lon")})
    assert nearest.json()[0]["lat"] == last["lat"]
    user = {"username": "test" + uuid4().hex[:12], "password": uuid4().hex}
    token = client.post("auth/register", json=user).raise_for_status().json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    for status in ("cancelled", "failed", "success"):
        order = client.post("wallet/topup", headers=headers, json={"amount": 50000}).raise_for_status().json()
        assert order["status"] == "pending"
        assert client.get("auth/me", headers=headers).json()["balance"] == 0
        url = "http://gateway:8090" + urlsplit(order["url"]).path
        assert "50.000 ₫" in client.get(url).raise_for_status().text
        altered = url.replace("/50000/", "/50001/")
        invalid = client.get(altered)
        assert invalid.status_code == 403 and "Quay lại CSMS" in invalid.text
        for _ in range(2):
            assert "href=" in client.post(url, data={"status": status}).raise_for_status().text
        history = client.get("wallet/payments", headers=headers).json()
        assert history[0]["status"] == status, history
        assert client.get("auth/me", headers=headers).json()["balance"] == (50000 if status == "success" else 0)
        print(status, "OK")
