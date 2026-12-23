# CSMS · Quản lý trạm sạc xe điện

Ứng dụng giả lập gồm React, FastAPI, PostgreSQL 18 và cổng nạp ví độc lập. Có thể tìm trạm công khai. Để sạc trực tiếp hoặc theo lịch, tài xế phải đăng nhập.

CSMS dành cho tài xế xe điện muốn tìm đường tới trạm, đặt lịch, theo dõi phiên và đối chiếu chi phí, cùng quản trị viên vận hành trạm/trụ.

## Cài đặt và chạy

Cần Docker Desktop (Windows/macOS) hoặc Docker Engine kèm Compose v2 (Linux). Khởi động Docker trước, kiểm tra bằng `docker info`. Khuyến nghị 8 GB RAM, còn ít nhất 5 GB dung lượng và có Internet để tải image/thư viện. Các cổng 5173, 8000 và 8090 cần còn trống.

### Windows

Tại thư mục csms, tạo .env từ .env.example nếu chưa có. Dùng cấu hình riêng cho từng môi trường.

~~~powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d --build
docker compose ps
~~~

### macOS/Linux

~~~sh
test -f .env || cp .env.example .env
docker compose up -d --build
docker compose ps
~~~

Mở [bản đồ](http://localhost:5173), [API](http://localhost:5173/api/docs). Database trống khởi tạo hai tài khoản từ `ADMIN_USERNAME`/`ADMIN_PASSWORD` và `DEMO_USERNAME`/`DEMO_PASSWORD`. Mặc định trong `.env.example` là admin và user, mật khẩu 123456. Tài xế khác tự đăng ký và nạp ví qua cổng mô phỏng ở cổng 8090.

## Dùng thử nghiệp vụ

1. Chọn trạm Hồ Tây từ bản đồ hoặc tìm kiếm, xem lịch của từng trụ.
2. Đăng nhập tài khoản user để bắt đầu sạc hoặc đặt trước. Lịch cần bắt đầu sau ít nhất một giờ.
3. Theo dõi mốc dừng dự kiến, chọn kết thúc phiên và xác nhận. Xem hóa đơn và đối chiếu thời lượng, tiền, thưởng tại Tài khoản.
4. Nạp ví từ thanh điều hướng, xác nhận/hủy ở cổng mô phỏng, sau đó mở lịch sử thanh toán.
5. Đăng nhập admin để kiểm tra cấu hình trụ và chức năng báo sự cố.

[Kịch bản demo chi tiết](docs/demo-and-accounts.md).

## Quy tắc chính

- Mỗi tài khoản và mỗi trụ chỉ có một phiên đang chạy. Lịch không được giao nhau theo trụ hoặc tài khoản.
- Đặt trước thu đủ cọc. Sạc trực tiếp dùng số dư hoặc thưởng, kể cả ví bằng 0. Hết giờ đặt vẫn được tiếp tục khi còn khả năng chi trả và chưa phải bàn giao.
- Thưởng có sẵn dùng trước. Mỗi 5 giờ thực trả cấp 1 giờ cho phiên sau. Giữ phần dư và tính đủ nhiều mốc.
- Khi trụ lỗi, miễn phí phiên bị ngắt, hoàn cọc và giữ nguyên quyền lợi. Các lịch còn hiệu lực trên trụ bị hủy và hoàn đủ.

[Đặc tả và sơ đồ](docs/README.md) · [Kiểm thử](tests/README.md) · [Cài đặt](docs/deployment-guide.md)

Compose dev mặc định dùng volume `<project>_db_data_v2`, riêng với volume của lược đồ cũ. Có thể đặt `CSMS_DB_VOLUME` trong `.env` để dùng một volume tương thích khác. Nếu muốn chạy trên một cơ sở dữ liệu mới, chọn tên volume chưa tồn tại. Volume cũ và dữ liệu hiện có vẫn được giữ để phục vụ sao lưu hoặc migration.

Backend kiểm tra lược đồ trước khi khởi tạo và dừng với danh sách cột/bảng còn thiếu nếu phát hiện schema không tương thích. Xem [hướng dẫn triển khai](docs/deployment-guide.md).

## Tìm đường bằng A*

Chọn trạm, rồi chọn **Từ vị trí của tôi** hoặc **Chọn điểm trên bản đồ**. Đường màu xanh thể hiện tuyến ô tô ngắn nhất trên mạng đường; danh sách đường và tổng khoảng cách của tuyến nằm trong chi tiết trạm. Các đoạn nối vị trí tới đường được vẽ nét đứt và không tính vào tổng khoảng cách hiển thị.

Backend dùng A* với trọng số độ dài từng đoạn đường (Haversine), heuristic là khoảng cách đường chim bay. Đồ thị có hướng xét chiều đường, giới hạn truy cập và cấm rẽ theo nút giao. Tối ưu theo quãng đường, không tính giao thông trực tiếp; giới hạn dữ liệu gồm các hạn chế theo thời gian và cấm rẽ qua nhiều đường. Vị trí xuất phát và trạm được chiếu lên đoạn đường gần nhất, kể cả giữa hai nút. Nếu không có tuyến kết nối, hệ thống mở rộng tới mạng đường chính có thể tiếp cận. Các đoạn nối chỉ là khoảng cách thẳng ước lượng, có thể phải tiếp cận bằng đường đi bộ thực tế.

Nguồn dữ liệu © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), giấy phép ODbL. Dữ liệu Hà Nội được trích xuất từ [Geofabrik](https://download.geofabrik.de/asia/vietnam/) và đóng gói trong backend. Ngoài vùng này, backend truy vấn [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API) theo khung vùng đã làm tròn, giới hạn 35 km đường chim bay. Có thể cấu hình OVERPASS_URL. Nếu không có dữ liệu hoặc dịch vụ không phản hồi, giao diện báo lỗi.

Để cập nhật dữ liệu địa phương, tải tệp Vietnam OSM PBF từ Geofabrik, cài Python package osmium, rồi chạy:

~~~sh
python scripts/extract-hanoi-roads.py vietnam.osm.pbf backend/app/data/hanoi-roads.json.gz
docker compose up -d --build
~~~
