import os
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.security import make_guest_token, verify_guest_token  # noqa: E402
from app.services.pricing import compute_amount, ensure_utc, money  # noqa: E402


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


@pytest.fixture(scope="session")
def base_url() -> str:
    port = os.environ.get("CSMS_TEST_PORT", "8011")
    env = os.environ.copy()
    env.setdefault("DATABASE_URL", "postgresql+asyncpg://csms:csms@localhost:5433/csms")
    env.setdefault("ADMIN_USERNAME", "admin")
    env.setdefault("ADMIN_PASSWORD", "123456")
    env.setdefault("TICK_INTERVAL_SECONDS", "2")

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            port,
        ],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        deadline = time.time() + 20
        while time.time() < deadline:
            try:
                r = httpx.get(f"{url}/api/health", timeout=2.0)
                if r.status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.4)
        else:
            proc.terminate()
            out = proc.stdout.read() if proc.stdout else ""
            raise RuntimeError(f"Backend test server failed to start:\n{out}")

        yield url
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.fixture(scope="session")
def admin_headers(base_url: str) -> dict[str, str]:
    username = os.environ.get("ADMIN_USERNAME", "admin")
    password = os.environ.get("ADMIN_PASSWORD", "123456")
    r = httpx.post(
        f"{base_url}/api/auth/login",
        json={"username": username, "password": password},
        timeout=5.0,
    )
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def test_station_and_chargers(base_url: str, admin_headers: dict[str, str]) -> dict:
    suffix = uuid.uuid4().hex[:6]
    r_st = httpx.post(
        f"{base_url}/api/admin/stations",
        headers=admin_headers,
        json={
            "address": f"Trạm Test Tự Động {suffix}, Hà Nội",
            "lat": 21.0285,
            "lon": 105.8542,
            "price_per_hour": 36000,
        },
        timeout=5.0,
    )
    assert r_st.status_code == 201, r_st.text
    station = r_st.json()

    chargers = []
    for code in ("T-01", "T-02", "T-03"):
        r_ch = httpx.post(
            f"{base_url}/api/admin/stations/{station['id']}/chargers",
            headers=admin_headers,
            json={"code": code},
            timeout=5.0,
        )
        assert r_ch.status_code == 201, r_ch.text
        chargers.append(r_ch.json())

    return {"station": station, "chargers": chargers}


# ---------------------------------------------------------------------------
# 1. Unit Tests: Pricing & Security
# ---------------------------------------------------------------------------
def test_pricing_money_and_compute_amount() -> None:
    t0 = datetime(2026, 12, 13, 10, 0, 0, tzinfo=timezone.utc)
    assert compute_amount(t0, t0 + timedelta(hours=1), Decimal("35000.00")) == Decimal("35000.00")
    assert compute_amount(t0, t0 + timedelta(minutes=30), Decimal("35000.00")) == Decimal("17500.00")
    assert compute_amount(t0, t0 + timedelta(minutes=20), Decimal("35000.00")) == Decimal("11666.67")
    assert compute_amount(t0, t0, Decimal("35000.00")) == Decimal("0.00")
    assert compute_amount(t0, t0 - timedelta(minutes=5), Decimal("35000.00")) == Decimal("0.00")
    assert money("123.455") == Decimal("123.46")
    assert ensure_utc(datetime(2026, 12, 13, 10, 0, 0)).tzinfo == timezone.utc


def test_guest_token_hmac_roundtrip() -> None:
    started = datetime(2026, 12, 13, 10, 15, 30, 123456, tzinfo=timezone.utc)
    token = make_guest_token(99, started)
    assert verify_guest_token(99, started, token) is True
    assert verify_guest_token(100, started, token) is False
    assert verify_guest_token(99, started, "invalid-token") is False
    assert verify_guest_token(99, started, None) is False


# ---------------------------------------------------------------------------
# 2. Health, Seed & Stations
# ---------------------------------------------------------------------------
def test_health_and_seed_stations(base_url: str) -> None:
    r_health = httpx.get(f"{base_url}/api/health", timeout=5.0)
    assert r_health.status_code == 200
    assert r_health.json() == {"status": "ok"}

    r_stations = httpx.get(f"{base_url}/api/stations", timeout=5.0)
    assert r_stations.status_code == 200
    stations = r_stations.json()
    assert len(stations) >= 14

    # Tìm kiếm tiếng Việt không dấu (UC-02)
    r_search = httpx.get(f"{base_url}/api/stations", params={"q": "ho tay"}, timeout=5.0)
    assert r_search.status_code == 200
    assert any("Hồ Tây" in s["address"] for s in r_search.json())


# ---------------------------------------------------------------------------
# 3. Auth & Wallet (UC-01)
# ---------------------------------------------------------------------------
def test_auth_register_login_change_password_and_wallet(base_url: str) -> None:
    uname = f"user_{uuid.uuid4().hex[:8]}"
    r_reg = httpx.post(
        f"{base_url}/api/auth/register",
        json={"username": uname, "password": "secret123"},
        timeout=5.0,
    )
    assert r_reg.status_code == 201
    data = r_reg.json()
    assert data["user"]["username"] == uname
    assert data["user"]["is_admin"] is False
    assert data["user"]["balance"] == 0
    headers = {"Authorization": f"Bearer {data['access_token']}"}

    # Đăng ký trùng username -> 409
    r_dup = httpx.post(
        f"{base_url}/api/auth/register",
        json={"username": uname, "password": "secret123"},
        timeout=5.0,
    )
    assert r_dup.status_code == 409

    # Sai mật khẩu -> 401
    r_bad = httpx.post(
        f"{base_url}/api/auth/login",
        json={"username": uname, "password": "wrong-password"},
        timeout=5.0,
    )
    assert r_bad.status_code == 401

    # Nạp ví 200.000 VND
    r_topup = httpx.post(
        f"{base_url}/api/wallet/topup",
        headers=headers,
        json={"amount": 200000},
        timeout=5.0,
    )
    assert r_topup.status_code == 200
    assert r_topup.json()["balance"] == 200000

    # Nạp số tiền <= 0 -> 422
    r_neg = httpx.post(
        f"{base_url}/api/wallet/topup",
        headers=headers,
        json={"amount": 0},
        timeout=5.0,
    )
    assert r_neg.status_code == 422

    # Đổi mật khẩu và đăng nhập lại bằng mật khẩu mới
    r_chg = httpx.post(
        f"{base_url}/api/auth/change-password",
        headers=headers,
        json={"current_password": "secret123", "new_password": "newpass123"},
        timeout=5.0,
    )
    assert r_chg.status_code == 204
    r_login2 = httpx.post(
        f"{base_url}/api/auth/login",
        json={"username": uname, "password": "newpass123"},
        timeout=5.0,
    )
    assert r_login2.status_code == 200


# ---------------------------------------------------------------------------
# 4. Reservations & Refund Policy (UC-03, UC-04)
# ---------------------------------------------------------------------------
def test_reservation_rules_overlap_and_cancel_100_percent(
    base_url: str, test_station_and_chargers: dict
) -> None:
    charger_id = test_station_and_chargers["chargers"][0]["id"]
    uname = f"resv_{uuid.uuid4().hex[:8]}"
    r_reg = httpx.post(
        f"{base_url}/api/auth/register",
        json={"username": uname, "password": "secret123"},
        timeout=5.0,
    )
    headers = {"Authorization": f"Bearer {r_reg.json()['access_token']}"}
    httpx.post(f"{base_url}/api/wallet/topup", headers=headers, json={"amount": 100000}, timeout=5.0)

    now = datetime.now(timezone.utc)
    # Đặt trước < 1 giờ -> 400
    r_soon = httpx.post(
        f"{base_url}/api/reservations",
        headers=headers,
        json={
            "charger_id": charger_id,
            "start_time": _iso(now + timedelta(minutes=30)),
            "end_time": _iso(now + timedelta(minutes=90)),
        },
        timeout=5.0,
    )
    assert r_soon.status_code == 400

    # Đặt thời lượng < 15 phút -> 400
    r_short = httpx.post(
        f"{base_url}/api/reservations",
        headers=headers,
        json={
            "charger_id": charger_id,
            "start_time": _iso(now + timedelta(hours=2)),
            "end_time": _iso(now + timedelta(hours=2, minutes=10)),
        },
        timeout=5.0,
    )
    assert r_short.status_code == 400

    # Đặt hợp lệ 1 giờ (đơn giá 36.000/h -> cọc 36.000)
    start_t = now + timedelta(hours=3)
    end_t = start_t + timedelta(hours=1)
    r_ok = httpx.post(
        f"{base_url}/api/reservations",
        headers=headers,
        json={
            "charger_id": charger_id,
            "start_time": _iso(start_t),
            "end_time": _iso(end_t),
        },
        timeout=5.0,
    )
    assert r_ok.status_code == 201, r_ok.text
    res_data = r_ok.json()
    assert res_data["deposit_amount"] == 36000.0
    assert res_data["status"] == "booked"

    # Kiểm tra số dư bị trừ còn 64.000
    me = httpx.get(f"{base_url}/api/auth/me", headers=headers, timeout=5.0).json()
    assert me["balance"] == 64000

    # Đặt trùng khung giờ -> 409
    r_overlap = httpx.post(
        f"{base_url}/api/reservations",
        headers=headers,
        json={
            "charger_id": charger_id,
            "start_time": _iso(start_t + timedelta(minutes=15)),
            "end_time": _iso(end_t + timedelta(minutes=15)),
        },
        timeout=5.0,
    )
    assert r_overlap.status_code == 409

    # Hủy lịch trước >= 1 giờ -> hoàn 100% cọc
    r_cancel = httpx.post(
        f"{base_url}/api/reservations/{res_data['id']}/cancel",
        headers=headers,
        timeout=5.0,
    )
    assert r_cancel.status_code == 200
    assert r_cancel.json()["refund_amount"] == 36000.0
    assert r_cancel.json()["status"] == "closed"

    me_after = httpx.get(f"{base_url}/api/auth/me", headers=headers, timeout=5.0).json()
    assert me_after["balance"] == 100000


# ---------------------------------------------------------------------------
# 5. Sessions: User & Guest (UC-05, UC-06)
# ---------------------------------------------------------------------------
def test_guest_and_user_charging_sessions(
    base_url: str, test_station_and_chargers: dict
) -> None:
    charger_id = test_station_and_chargers["chargers"][1]["id"]

    # Khách vãng lai bắt đầu sạc
    r_guest_start = httpx.post(
        f"{base_url}/api/sessions/start",
        json={"charger_id": charger_id},
        timeout=5.0,
    )
    assert r_guest_start.status_code == 201, r_guest_start.text
    g_session = r_guest_start.json()
    assert g_session["user_id"] is None
    assert g_session["guest_token"]

    # Không cho mở phiên thứ 2 trên cùng trụ -> 409
    r_second = httpx.post(
        f"{base_url}/api/sessions/start",
        json={"charger_id": charger_id},
        timeout=5.0,
    )
    assert r_second.status_code == 409

    # Dừng phiên với X-Guest-Token sai -> 403
    r_wrong_tok = httpx.post(
        f"{base_url}/api/sessions/{g_session['id']}/stop",
        headers={"X-Guest-Token": "bad-token"},
        timeout=5.0,
    )
    assert r_wrong_tok.status_code == 403

    # Dừng phiên với X-Guest-Token đúng -> 200
    r_guest_stop = httpx.post(
        f"{base_url}/api/sessions/{g_session['id']}/stop",
        headers={"X-Guest-Token": g_session["guest_token"]},
        timeout=5.0,
    )
    assert r_guest_stop.status_code == 200
    assert r_guest_stop.json()["status"] == "completed"

    # User số dư = 0 (< 1h giá 36.000) bắt đầu sạc vãng lai -> 402
    uname = f"sess_{uuid.uuid4().hex[:8]}"
    r_reg = httpx.post(
        f"{base_url}/api/auth/register",
        json={"username": uname, "password": "secret123"},
        timeout=5.0,
    )
    headers = {"Authorization": f"Bearer {r_reg.json()['access_token']}"}
    r_low = httpx.post(
        f"{base_url}/api/sessions/start",
        headers=headers,
        json={"charger_id": charger_id},
        timeout=5.0,
    )
    assert r_low.status_code == 402

    # Nạp 50.000 -> bắt đầu và dừng sạc thành công
    httpx.post(f"{base_url}/api/wallet/topup", headers=headers, json={"amount": 50000}, timeout=5.0)
    r_u_start = httpx.post(
        f"{base_url}/api/sessions/start",
        headers=headers,
        json={"charger_id": charger_id},
        timeout=5.0,
    )
    assert r_u_start.status_code == 201
    u_sess_id = r_u_start.json()["id"]

    r_u_stop = httpx.post(
        f"{base_url}/api/sessions/{u_sess_id}/stop",
        headers=headers,
        timeout=5.0,
    )
    assert r_u_stop.status_code == 200
    assert r_u_stop.json()["status"] == "completed"


# ---------------------------------------------------------------------------
# 6. Admin Permissions, Offline Refund Transaction & Cleanup (UC-09, EB-08)
# ---------------------------------------------------------------------------
def test_admin_offline_refund_and_delete_guards(
    base_url: str, admin_headers: dict[str, str], test_station_and_chargers: dict
) -> None:
    station_id = test_station_and_chargers["station"]["id"]
    charger_id = test_station_and_chargers["chargers"][2]["id"]

    # User thường gọi admin overview -> 403
    uname = f"nonadm_{uuid.uuid4().hex[:8]}"
    u_token = httpx.post(
        f"{base_url}/api/auth/register",
        json={"username": uname, "password": "secret123"},
        timeout=5.0,
    ).json()["access_token"]
    u_headers = {"Authorization": f"Bearer {u_token}"}
    assert httpx.get(f"{base_url}/api/admin/overview", headers=u_headers, timeout=5.0).status_code == 403

    # User nạp 100.000 và đặt lịch 1 giờ trên T-03 (cọc 36.000 -> còn 64.000)
    httpx.post(f"{base_url}/api/wallet/topup", headers=u_headers, json={"amount": 100000}, timeout=5.0)
    start_t = datetime.now(timezone.utc) + timedelta(hours=2)
    r_res = httpx.post(
        f"{base_url}/api/reservations",
        headers=u_headers,
        json={
            "charger_id": charger_id,
            "start_time": _iso(start_t),
            "end_time": _iso(start_t + timedelta(hours=1)),
        },
        timeout=5.0,
    )
    assert r_res.status_code == 201

    # Đồng thời cho khách vãng lai sạc trên T-03
    r_g = httpx.post(
        f"{base_url}/api/sessions/start",
        json={"charger_id": charger_id},
        timeout=5.0,
    )
    assert r_g.status_code == 201
    g_session_id = r_g.json()["id"]

    # Admin chuyển T-03 sang offline -> ngắt 1 phiên (0 VND) + hoàn 100% cọc cho 1 lịch đặt
    r_off = httpx.post(
        f"{base_url}/api/admin/chargers/{charger_id}/status",
        headers=admin_headers,
        json={"status": "offline"},
        timeout=5.0,
    )
    assert r_off.status_code == 200, r_off.text
    off_body = r_off.json()
    assert off_body["charger"]["status"] == "offline"
    assert off_body["stopped_sessions"] == 1
    assert off_body["refunded_reservations"] == 1

    # Kiểm tra user được hoàn 100% về 100.000 và phiên khách vãng lai total_amount == 0
    assert httpx.get(f"{base_url}/api/auth/me", headers=u_headers, timeout=5.0).json()["balance"] == 100000
    g_detail = httpx.get(f"{base_url}/api/sessions/{g_session_id}", timeout=5.0).json()
    assert g_detail["status"] == "completed"
    assert g_detail["total_amount"] == 0.0

    # Không cho xóa trụ đã có lịch sử -> 409
    r_del_used = httpx.delete(
        f"{base_url}/api/admin/chargers/{charger_id}",
        headers=admin_headers,
        timeout=5.0,
    )
    assert r_del_used.status_code == 409

    # Mở lại available
    r_on = httpx.post(
        f"{base_url}/api/admin/chargers/{charger_id}/status",
        headers=admin_headers,
        json={"status": "available"},
        timeout=5.0,
    )
    assert r_on.status_code == 200
    assert r_on.json()["charger"]["status"] == "available"

    # Tạo trụ mới chưa có lịch sử và xóa thành công -> 204
    r_tmp = httpx.post(
        f"{base_url}/api/admin/stations/{station_id}/chargers",
        headers=admin_headers,
        json={"code": "TEMP-DEL"},
        timeout=5.0,
    )
    assert r_tmp.status_code == 201
    tmp_id = r_tmp.json()["id"]
    assert httpx.delete(
        f"{base_url}/api/admin/chargers/{tmp_id}",
        headers=admin_headers,
        timeout=5.0,
    ).status_code == 204

    # Overview admin trả về đủ các trường
    r_ov = httpx.get(f"{base_url}/api/admin/overview", headers=admin_headers, timeout=5.0)
    assert r_ov.status_code == 200
    assert r_ov.json()["total_stations"] >= 14
