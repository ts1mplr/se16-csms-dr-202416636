# Tổng hợp kết quả kiểm thử

| Phạm vi | Kết quả | Bằng chứng có thể chạy lại |
|---|---|---|
| Backend | 24 unit test đạt trên mã hiện tại, gồm định tuyến | [Unit backend](../backend/tests) |
| Frontend | 3 unit test và build đạt trên mã hiện tại | [Giờ đặt](../frontend/app/tests/reservation-time.test.mjs), [đoạn đường](../frontend/app/tests/route-steps.test.mjs) |
| Nghiệp vụ và Observer tích hợp | Chưa chạy lại trên mã hiện tại | [ASGI và PostgreSQL](../tests/smoke/test_csms_e2e.py) |
| Nạp ví | Chưa chạy lại trên mã hiện tại | [HTTP qua Nginx và gateway](../tests/smoke/gateway.py) |
| Giao diện | Chưa chạy lại trên mã hiện tại | [Smoke Chromium](../tests/smoke/browser_ui.py), [ca UI](../tests/ui-test-cases.md) |

Chi tiết phần đã chạy nằm trong [báo cáo thực thi](test-execution-report.md).
