"""Playwright smoke test against a dev stack with default demo data."""
import re
from os import getenv
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

base_url = getenv("CSMS_UI_URL", "http://localhost:5173").rstrip("/")
channel = getenv("CSMS_BROWSER_CHANNEL", "msedge") or None
evidence_dir = getenv("CSMS_EVIDENCE_DIR")

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel=channel, headless=True)
    page = browser.new_page(
        viewport={"width": 1440, "height": 1000},
        geolocation={"latitude": 21.0285, "longitude": 105.8542},
        permissions=["geolocation"],
    )
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{base_url}/register", wait_until="domcontentloaded")
    page.get_by_role("heading", name="Đăng ký").wait_for()
    if evidence_dir:
        page.screenshot(path=Path(evidence_dir) / "register.png")
    page.goto(f"{base_url}/", wait_until="domcontentloaded")
    station = page.get_by_role("button", name="Trạm sạc Hồ Tây")
    station.first.click()
    with page.expect_response(lambda response: "/route?" in response.url, timeout=60000) as route_response:
        page.get_by_role("button", name="Từ vị trí của tôi").click()
    assert route_response.value.ok, route_response.value.status
    route = route_response.value.json()
    assert route["coordinates"] and route["distance_m"] > 0 and route["steps"]
    page.get_by_text("Quãng đường tính theo tuyến ô tô màu xanh.").wait_for(timeout=60000)
    expect(page.locator(".leaflet-overlay-pane path").first).to_be_visible()
    if evidence_dir:
        page.screenshot(path=Path(evidence_dir) / "uc01-route.png")
    page.get_by_role("button", name="Xóa lộ trình").click()
    expect(page.get_by_text("Quãng đường tính theo tuyến ô tô màu xanh.")).to_have_count(0)
    page.get_by_text("Đăng nhập để sạc", exact=True).first.click()
    page.locator("form input").first.fill(getenv("DEMO_USERNAME", "user"))
    page.locator("input[type=password]").fill(getenv("DEMO_PASSWORD", "123456"))
    page.locator("button[type=submit]").click()
    stop = page.get_by_text("Kết thúc phiên", exact=True).first
    station.first.click()
    start = page.get_by_text("Bắt đầu sạc", exact=True).first
    start.click()
    stop.wait_for()
    page.reload(wait_until="domcontentloaded")
    stop.wait_for()
    if evidence_dir:
        page.get_by_role("complementary").screenshot(path=Path(evidence_dir) / "uc04-session-restored.png")
    stop.click()
    receipt = page.get_by_role("heading", name="Hoá đơn phiên sạc")
    receipt.wait_for()
    if evidence_dir:
        receipt.locator("..").screenshot(path=Path(evidence_dir) / "uc05-receipt.png")
    page.goto(f"{base_url}/profile")
    page.get_by_text("+ Nạp tiền").click()
    page.get_by_role("button", name=re.compile(r"^50[.,]000")).click()
    expect(page.get_by_role("spinbutton", name="Số tiền (VND)")).to_have_value("50000")
    with page.expect_request("**/api/wallet/topup") as checkout:
        page.locator("form").get_by_role("button", name="Nạp tiền", exact=True).click()
    assert checkout.value.post_data_json["amount"] == 50000
    cancel = page.get_by_text("Hủy giao dịch")
    cancel.wait_for()
    _, route, reference, amount, _ = urlsplit(page.url).path.split("/")
    assert route == "pay" and amount == "50000"
    cancel.click()
    page.get_by_text("Đã hủy", exact=True).wait_for()
    if evidence_dir:
        page.get_by_role("main").screenshot(path=Path(evidence_dir) / "uc06-gateway-cancelled.png")
    page.get_by_text("Quay lại CSMS").click()
    page.get_by_text("+ Nạp tiền").wait_for()
    cancelled = page.get_by_text(f"Nạp ví · Đã hủy · {reference}", exact=True)
    cancelled.scroll_into_view_if_needed()
    if evidence_dir:
        page.screenshot(path=Path(evidence_dir) / "uc07-wallet-history.png")
    page.goto(f"{base_url}/admin", wait_until="domcontentloaded")
    page.get_by_role("heading", name="Không có quyền truy cập").wait_for()
    admin = browser.new_page(viewport={"width": 1440, "height": 1000})
    admin.goto(f"{base_url}/login", wait_until="domcontentloaded")
    admin.locator("form input").first.fill(getenv("ADMIN_USERNAME", "admin"))
    admin.locator("input[type=password]").fill(getenv("ADMIN_PASSWORD", "123456"))
    with admin.expect_response(lambda response: response.url.endswith("/api/auth/login")) as admin_login:
        admin.locator("button[type=submit]").click()
    assert admin_login.value.ok, admin_login.value.status
    admin.wait_for_url(f"{base_url}/")
    with admin.expect_response(lambda response: response.url.endswith("/api/admin/stations")) as admin_stations:
        admin.goto(f"{base_url}/admin", wait_until="domcontentloaded")
    assert admin_stations.value.ok, admin_stations.value.status
    admin.get_by_role("button", name="Trạm & Trụ").wait_for()
    admin.get_by_text("Trạm sạc Hồ Tây", exact=False).first.wait_for()
    if evidence_dir:
        admin.screenshot(path=Path(evidence_dir) / "admin.png")
    admin.close()
    assert not errors, errors
    browser.close()
    print(f"{channel or 'Chromium'} UI OK")
