# Ảnh kiểm thử CSMS

Ảnh được chụp ngày 18/12/2026 bằng [smoke test Playwright](../../tests/smoke/browser_ui.py) trên stack Docker Compose dev với PostgreSQL và gateway mô phỏng. Tài khoản và giao dịch thuộc dữ liệu thử.

| Ca sử dụng | Quan sát | Ảnh |
|---|---|---|
| UC04 | Phiên đang sạc được khôi phục sau khi tải lại trang. | [Phiên sau tải lại](uc04-session-restored.png) |
| UC05 | Sau khi dừng, giao diện mở hóa đơn phiên sạc. | [Biên nhận](uc05-receipt.png) |
| UC06 | Gateway xác nhận lệnh nạp 50.000 đồng đã hủy. | [Kết quả tại gateway](uc06-gateway-cancelled.png) |
| UC07 | Hồ sơ ghi đúng lệnh nạp với trạng thái đã hủy. | [Lịch sử ví](uc07-wallet-history.png) |

[Cách chụp lại](../../tests/README.md#trình-duyệt) · [Kết quả thực thi](../test-execution-report.md)
