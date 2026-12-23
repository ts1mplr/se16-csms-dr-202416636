# Dựng môi trường

[Chạy nhanh](../README.md) dùng compose.yaml để build từ mã nguồn. PostgreSQL cần quyền tạo extension btree_gist. Backend tạo bảng và dữ liệu mẫu khi khởi động. Không chạy chồng DDL lên lược đồ có sẵn.

[Sơ đồ các nút và kết nối](deployment-diagram.md#52-các-nút-triển-khai)

Compose dev dùng volume `<project>_db_data_v2`. Compose production giữ tên volume đã cấu hình để bảo toàn dữ liệu khi cập nhật image. Với database có lược đồ cũ, đặt `CSMS_DB_VOLUME` thành tên volume mới trong `.env` trước khi khởi động lại. Volume trước đó được giữ để có thể sao lưu hoặc chuyển đổi dữ liệu khi cần. Seed chỉ tạo tài khoản demo và admin từ biến môi trường trên database trống.

1. Tạo database trống, cấu hình POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB và DATABASE_URL nhất quán. Đổi JWT_SECRET, GATEWAY_SECRET và mật khẩu mẫu.
2. GATEWAY_URL là địa chỉ trình duyệt mở được. RETURN_URL trỏ về /profile. WEBHOOK_URL dùng mạng Compose tới backend. Khi chạy khác máy cần cấu hình lại hai URL công khai.
3. Dùng docker compose config --quiet, khởi động, kiểm tra /api/health, sau đó chạy [kiểm thử](../tests/README.md).
4. `compose.prod.yaml` dùng ba image ứng dụng đã xuất bản. Đặt `CSMS_IMAGE_TAG` bằng SHA ngắn của một pipeline thành công trong `.env` trên máy triển khai để cả ba image cùng phiên bản khi chạy thủ công. Job deploy GitLab chép compose.prod.yaml lên VPS và truyền SHA của chính pipeline qua biến CSMS_IMAGE_TAG. Đặt reverse proxy HTTPS trước hai dịch vụ web. Cổng mô phỏng cho phép tự xác nhận nạp, chỉ dành cho trình diễn nội bộ.

~~~sh
docker compose -f compose.prod.yaml config --quiet
docker compose -f compose.prod.yaml pull
docker compose -f compose.prod.yaml up -d
docker compose -f compose.prod.yaml ps
~~~

Nghiệm thu trên URL được cấp cho môi trường đó. Mở giao diện, kiểm tra `/api/health`, xem danh sách trạm và đi qua [kịch bản demo](demo-and-accounts.md). Khi cập nhật một stack đã có dữ liệu, đối chiếu điều kiện lược đồ trong [gói bàn giao](release.md) trước khi thay image.

Khóa giao dịch chung ưu tiên tính nhất quán trong môi trường dev. Cần đo tải và đánh giá lại phạm vi khóa trước khi mở rộng.
