# CSMS · Quản lý trạm sạc xe điện

Nhóm 10 VietCam United · OOAD · ThS. Lê Tấn Hùng

Ứng dụng giả lập gồm React, FastAPI, PostgreSQL 18 và cổng nạp ví độc lập. Có thể tìm trạm công khai. Để sạc trực tiếp hoặc theo lịch, tài xế phải đăng nhập.

## Chạy trên Docker Desktop

Tại thư mục csms, tạo .env từ .env.example nếu chưa có. Dùng cấu hình riêng cho từng môi trường.

~~~powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d --build
docker compose ps
~~~

Mở [bản đồ](http://localhost:5173), [API](http://localhost:8000/api/docs). Tài khoản dev mặc định là user, user2 và admin, mật khẩu 123456. Với tài khoản mới, mở Hồ sơ, chọn nạp ví và xác nhận trên trang giả lập ở cổng 8090. Chỉ xác nhận thành công mới tăng ví. Không dùng tiền thật.

## Quy tắc chính

- Mỗi tài khoản và mỗi trụ chỉ có một phiên đang chạy. Lịch không được giao nhau theo trụ hoặc tài khoản.
- Đặt trước thu đủ cọc. Sạc trực tiếp dùng số dư hoặc thưởng, kể cả ví bằng 0. Hết giờ đặt vẫn được tiếp tục khi còn khả năng chi trả và chưa phải bàn giao.
- Thưởng có sẵn dùng trước. Mỗi 5 giờ thực trả cấp 1 giờ cho phiên sau. Giữ phần dư và tính đủ nhiều mốc.
- Khi trụ lỗi, miễn phí phiên bị ngắt, hoàn cọc và giữ nguyên quyền lợi. Các lịch còn hiệu lực trên trụ bị hủy và hoàn đủ.

[Đặc tả và sơ đồ](docs/README.md) · [Kiểm thử](tests/README.md) · [Cài đặt](docs/deployment-guide.md)

Lược đồ mới yêu cầu database trống có btree_gist. Không dùng volume bản cũ. Lệnh docker compose down giữ dữ liệu. Thêm -v sẽ xóa dữ liệu dev.
