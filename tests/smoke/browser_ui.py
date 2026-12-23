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
        locale="vi-VN",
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
    page.route("**/api/stations?*", lambda route: route.abort())
    page.get_by_role("searchbox").fill("ho tay")
    expect(page.get_by_role("alert")).to_contain_text("Không kết nối được máy chủ")
    page.wait_for_timeout(6100)
    expect(page.get_by_role("alert")).to_be_visible()
    page.get_by_role("alert").get_by_role("button", name="Đóng").click()
    page.unroute("**/api/stations?*")
    page.get_by_role("searchbox").fill("")
    station.first.click()
    page.get_by_text("Đăng nhập để sạc", exact=True).first.click()
    page.locator("form input").first.fill(getenv("DEMO_USERNAME", "user"))
    page.locator("input[type=password]").fill(getenv("DEMO_PASSWORD", "123456"))
    page.locator("button[type=submit]").click()
    stop = page.get_by_text("Kết thúc phiên", exact=True).first
    expect(page.get_by_role("heading", name=re.compile("Trạm sạc Hồ Tây"))).to_be_visible()
    start = page.get_by_text("Bắt đầu sạc", exact=True).first
    start.click()
    stop.wait_for()
    page.reload(wait_until="domcontentloaded")
    stop.wait_for()
    expect(page.get_by_text("Dự kiến dừng lúc", exact=False)).to_be_visible()
    page.wait_for_timeout(1500)
    if evidence_dir:
        page.get_by_role("complementary").screenshot(path=Path(evidence_dir) / "uc04-session-restored.png")
    # Let a nonzero duration accrue before verifying the receipt.
    page.wait_for_timeout(2200)
    stop.click()
    expect(page.get_by_role("dialog", name="Xác nhận kết thúc phiên")).to_be_visible()
    page.keyboard.press("Escape")
    expect(stop).to_be_visible()
    stop.click()
    page.get_by_role("button", name="Xác nhận kết thúc").click()
    receipt = page.get_by_role("heading", name="Hóa đơn phiên sạc")
    receipt.wait_for()
    expect(page.get_by_text("Đơn giá", exact=True)).to_be_visible()
    expect(page.get_by_text("Thời lượng", exact=True)).to_be_visible()
    if evidence_dir:
        page.get_by_role("dialog", name="Hóa đơn phiên sạc").screenshot(path=Path(evidence_dir) / "uc05-receipt.png")
    page.goto(f"{base_url}/profile")
    page.get_by_role("button", name="Chi tiết", exact=True).first.click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.keyboard.press("Escape")
    page.get_by_label("Từ ngày").fill("2099-01-01")
    expect(page.get_by_role("button", name="Chi tiết", exact=True)).to_have_count(0)
    page.get_by_role("button", name="Xóa bộ lọc").click()
    page.get_by_text("+ Nạp tiền").click()
    page.get_by_role("spinbutton", name="Số tiền (VND)").fill("200000000")
    page.locator("form").get_by_role("button", name="Nạp tiền", exact=True).click()
    expect(page.get_by_role("alert")).to_contain_text("100.000.000")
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
    admin.get_by_role("button", name="+ Thêm trạm").click()
    admin.get_by_label("Địa chỉ").fill("Trạm kiểm tra dữ liệu")
    admin.get_by_label("Vĩ độ (lat)").fill("")
    admin.get_by_label("Đơn giá (VND/giờ)").fill("0")
    admin.get_by_role("button", name="Lưu", exact=True).click()
    expect(admin.get_by_role("alert")).to_contain_text("Vĩ độ")
    admin.get_by_role("button", name="Hủy", exact=True).click()

    # Verify phone layout, reservation and refund via the driver UI.
    page.goto(f"{base_url}/", wait_until="domcontentloaded")
    page.set_viewport_size({"width": 375, "height": 812})
    expect(page.get_by_label("Số dư ví")).to_be_visible()
    station.first.click()
    page.get_by_role("button", name="Đặt trước", exact=True).first.click()
    expect(page.get_by_role("dialog")).to_be_visible()
    if evidence_dir:
        page.screenshot(path=Path(evidence_dir) / "uc02-reservation-mobile.png")
    with page.expect_response(lambda response: response.url.endswith("/api/reservations") and response.request.method == "POST") as booked:
        page.get_by_role("button", name="Xác nhận đặt trước").click()
    assert booked.value.status == 201, booked.value.text()
    booking = booked.value.json()
    page.get_by_role("link", name="Tài khoản").click()
    expect(page.get_by_label("Số dư ví")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    booking_row = page.get_by_role("row").filter(has_text=f"Lịch #{booking['id']}")
    booking_row.get_by_role("button", name="Hủy", exact=True).click()
    with page.expect_response(lambda response: response.url.endswith(f"/{booking['id']}/cancel")) as refunded:
        page.get_by_role("dialog", name="Xác nhận hủy lịch").get_by_role("button", name="Xác nhận").click()
    assert refunded.value.ok and refunded.value.json()["refund_amount"] == booking["deposit_amount"]
    expect(booking_row.get_by_text("Đã hủy", exact=True)).to_be_visible()
    if evidence_dir:
        page.screenshot(path=Path(evidence_dir) / "uc03-cancel-mobile.png")
    page.set_viewport_size({"width": 1440, "height": 1000})

    # Exercise the incident and reopening from the administrator UI while a driver charges.
    page.goto(f"{base_url}/")
    station.first.click()
    with page.expect_response(lambda response: response.url.endswith("/api/sessions/start")) as active_response:
        page.get_by_text("Bắt đầu sạc", exact=True).first.click()
    assert active_response.value.status == 201
    active = active_response.value.json()
    page.wait_for_timeout(2200)
    station_card = admin.get_by_text("Trạm sạc Hồ Tây", exact=False).first.locator("../..")
    station_card.get_by_role("button", name="Xem trụ").click()
    row = admin.get_by_role("row").filter(has_text=active["charger_code"])
    row.get_by_role("button", name="Bảo trì", exact=True).click()
    admin.get_by_role("dialog", name="Xác nhận báo sự cố").get_by_role("button", name="Xác nhận").click()
    with admin.expect_response(lambda response: response.request.method == "PATCH" and response.url.endswith(f"/chargers/{active['charger_id']}")) as fault:
        admin.get_by_role("dialog", name="Lý do thay đổi trạng thái trụ").get_by_role("button", name="Xác nhận").click()
    assert fault.value.ok and fault.value.json()["stopped_sessions"] == 1
    expect(page.get_by_role("dialog", name="Hóa đơn phiên sạc").get_by_text("Sự cố – miễn phí và bảo toàn thưởng")).to_be_visible(timeout=15000)
    if evidence_dir:
        page.get_by_role("dialog", name="Hóa đơn phiên sạc").screenshot(path=Path(evidence_dir) / "uc09-fault.png")
    page.keyboard.press("Escape")
    row.get_by_role("button", name="Mở lại", exact=True).click()
    admin.get_by_role("dialog", name="Lý do thay đổi trạng thái trụ").get_by_role("button", name="Xác nhận").click()
    expect(row.get_by_role("button", name="Bảo trì", exact=True)).to_be_visible()
    charger_card = page.get_by_text("Trụ " + active["charger_code"], exact=True).locator("../..").locator("..")
    charger_card.get_by_role("button", name="Bắt đầu sạc", exact=True).click(timeout=15000)
    page.get_by_role("button", name="Kết thúc phiên", exact=True).first.click()
    page.get_by_role("button", name="Xác nhận kết thúc").click()
    expect(page.get_by_role("dialog", name="Hóa đơn phiên sạc")).to_be_visible()
    admin.close()
    assert not errors, errors
    browser.close()
    print(f"{channel or 'Chromium'} UI OK")
