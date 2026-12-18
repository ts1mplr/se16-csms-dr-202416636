"""Playwright smoke test against a dev stack with default demo data."""
from os import getenv

from playwright.sync_api import sync_playwright

base_url = getenv("CSMS_UI_URL", "http://localhost:5173").rstrip("/")
channel = getenv("CSMS_BROWSER_CHANNEL", "msedge") or None

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel=channel, headless=True)
    page = browser.new_page()
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{base_url}/", wait_until="domcontentloaded")
    station = page.get_by_role("button", name="Trạm sạc Hồ Tây")
    station.first.click()
    page.get_by_text("Đăng nhập để sạc", exact=True).first.click()
    page.locator("form input").first.fill("user")
    page.locator("input[type=password]").fill("123456")
    page.locator("button[type=submit]").click()
    stop = page.get_by_text("Kết thúc phiên", exact=True).first
    station.first.click()
    start = page.get_by_text("Bắt đầu sạc", exact=True).first
    start.click()
    stop.wait_for()
    page.reload(wait_until="domcontentloaded")
    stop.click()
    page.get_by_text("Hoá đơn phiên sạc").wait_for()
    page.goto(f"{base_url}/profile")
    page.get_by_text("+ Nạp tiền").click()
    page.locator("form input").first.fill("50000")
    page.get_by_text("Nạp tiền", exact=True).last.click()
    page.get_by_text("Hủy giao dịch").click()
    page.get_by_text("Quay lại CSMS").click()
    page.get_by_text("+ Nạp tiền").wait_for()
    assert not errors, errors
    browser.close()
    print(f"{channel or 'Chromium'} UI OK")
