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
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{base_url}/", wait_until="domcontentloaded")
    station = page.get_by_role("button", name="Trạm sạc Hồ Tây")
    station.first.click()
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
    assert not errors, errors
    browser.close()
    print(f"{channel or 'Chromium'} UI OK")
