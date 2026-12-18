# Dựng môi trường

[Chạy nhanh](../README.md) dùng compose.yaml để build từ mã nguồn. PostgreSQL cần quyền tạo extension btree_gist. Backend tạo bảng và dữ liệu mẫu khi khởi động. Không chạy chồng DDL lên lược đồ có sẵn.

![Triển khai](figures/216.png)

1. Tạo database trống, cấu hình POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB và DATABASE_URL nhất quán. Đổi JWT_SECRET, GATEWAY_SECRET và mật khẩu mẫu.
2. GATEWAY_URL là địa chỉ trình duyệt mở được. RETURN_URL trỏ về /profile. WEBHOOK_URL dùng mạng Compose tới backend. Khi chạy khác máy cần cấu hình lại hai URL công khai.
3. Dùng docker compose config --quiet, khởi động, kiểm tra /api/health, sau đó chạy [kiểm thử](../tests/README.md).
4. compose.prod.yaml dùng ba image ứng dụng đã xuất bản. Chỉ sử dụng khi image cùng phiên bản và có database mới. Đặt reverse proxy HTTPS trước hai dịch vụ web. Cổng mô phỏng cho phép tự xác nhận nạp, chỉ dành cho trình diễn nội bộ.

Khóa giao dịch chung ưu tiên tính nhất quán trong môi trường dev. Cần đo tải và đánh giá lại phạm vi khóa trước khi mở rộng.
