# Tổng hợp kết quả kiểm thử

| Phạm vi | Kết quả | Bằng chứng có thể chạy lại |
|---|---|---|
| Backend | 18 unit test đạt | [Unit backend](../backend/tests) |
| Frontend | 1 unit test với 5 đầu vào và build đạt | [Ca hồi quy giờ đặt](../frontend/app/tests/reservation-time.test.mjs) |
| Nghiệp vụ | TC01–17 đạt, ví đối soát khớp | [ASGI và PostgreSQL](../tests/smoke/test_csms_e2e.py) |
| Observer | 9 phiên quyết toán, 9 thông báo, không trùng | [ASGI](../tests/smoke/test_csms_e2e.py) và [unit Observer](../backend/tests/test_session_observers.py) |
| Nạp ví | Đạt ba trạng thái và gửi lại | [HTTP qua Nginx và gateway](../tests/smoke/gateway.py) |
| Giao diện | Smoke Chromium đạt | [Đăng nhập, sạc, tải lại, dừng và hủy nạp](../tests/smoke/browser_ui.py) |

Chi tiết môi trường, phần đã chạy và đầu ra nằm trong [báo cáo thực thi](test-execution-report.md). Dùng [báo cáo lỗi](bug-report.md) để đối chiếu ba phát hiện của bản trước và kết quả rà soát hiện hành.
