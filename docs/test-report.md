# Kết quả kiểm thử cục bộ

| Phạm vi | Kết quả | Bằng chứng có thể chạy lại |
|---|---|---|
| Backend | 15 kiểm thử đạt | unittest discover |
| Nghiệp vụ | Đạt các nhóm tình huống TC01–17 | [ASGI và PostgreSQL](../tests/smoke/test_csms_e2e.py) |
| Nạp ví | Đạt ba trạng thái và gửi lại | [HTTP qua Nginx và gateway](../tests/smoke/gateway.py) |
| Giao diện | Build và Edge đạt | [Đăng nhập, sạc, tải lại, dừng và hủy nạp](../tests/smoke/browser_ui.py) |

Các kịch bản tự động dùng đồng hồ kiểm soát được, có thể khác số liệu minh họa ở bảng nghiệm thu. Chưa đo tải, chưa thử cổng ngân hàng hoặc triển khai từ xa. [Cách tái hiện](../tests/README.md).
