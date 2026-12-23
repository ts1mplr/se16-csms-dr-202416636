# Ảnh kiểm thử CSMS

[Đầu ra kiểm thử ASGI và gateway](test-run.md) ghi kết quả chạy thực tế. Các ảnh dưới đây được chụp trên stack dev ngày 23/12/2026 bằng Microsoft Edge và [smoke test Playwright](../../tests/smoke/browser_ui.py); dữ liệu đều là dữ liệu thử.

| Nội dung | Ảnh |
|---|---|
| Tuyến đường từ vị trí giả lập tới trạm Hồ Tây | [Bản đồ và tuyến đường](uc01-route.png) |
| Màn hình đăng ký | [Đăng ký](register.png) |
| Hộp đặt trước trên viewport 375 px | [Đặt lịch](uc02-reservation-mobile.png) |
| Lịch đã hủy và số tiền hoàn trên viewport 375 px | [Hủy lịch](uc03-cancel-mobile.png) |
| Phiên đang sạc sau khi tải lại | [Phiên sạc](uc04-session-restored.png) |
| Biên nhận sau khi dừng | [Biên nhận](uc05-receipt.png) |
| Kết quả hủy nạp ở gateway | [Gateway](uc06-gateway-cancelled.png) |
| Lịch sử giao dịch sau khi hủy | [Lịch sử ví](uc07-wallet-history.png) |
| Trang quản trị sau khi tải danh sách trạm | [Quản trị](admin.png) |
| Biên nhận miễn phí khi trụ đang sạc gặp sự cố | [Sự cố](uc09-fault.png) |

Ảnh và smoke test chỉ xác nhận các luồng được nêu; xem [ca UI](../../tests/ui-test-cases.md) cho phạm vi kiểm tra rộng hơn và [cách chạy lại](../../tests/README.md#trình-duyệt).
