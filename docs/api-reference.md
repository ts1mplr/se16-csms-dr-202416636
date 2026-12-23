# Giao diện dịch vụ

## Hợp đồng API hiện tại

| Phương thức và đường dẫn | Dữ liệu vào và kết quả chính |
|---|---|
| GET /api/stations | Vị trí hoặc địa chỉ. Trả trạm và giá. |
| GET /api/stations/{id} | Trả trụ, trạng thái, lịch khả dụng và cờ reserved_for_me khi người gọi đã đăng nhập. |
| GET /api/stations/{id}/route?lat=...&lon=... | Tính đường ngắn nhất bằng A*, trả tọa độ tuyến, khoảng cách theo mét và các đoạn đường. |
| POST /api/reservations | Trụ, giờ bắt đầu và kết thúc. Trả mã lịch và cọc. |
| POST /api/reservations/{id}/cancel | Kiểm tra chủ lịch, trả số tiền hoàn. |
| POST /api/sessions/start | Mã trụ. Trả phiên và thời điểm dừng dự kiến. |
| POST /api/sessions/{id}/stop | Trả biên nhận, đơn giá lưu tại phiên, cọc, phí, thu thêm, tiền hoàn và thưởng. |
| GET /api/sessions/{id} | Chỉ chủ phiên nhận chi tiết, 404 khi không tồn tại hoặc thuộc người khác. |
| GET /api/sessions/me | Lịch sử phiên và thông tin mốc dừng nếu có phiên đang chạy. |
| POST /api/wallet/topup | Số tiền. Trả mã lệnh và địa chỉ thanh toán. |
| POST /api/wallet/webhook | Nhận xác nhận từ cổng, xử lý một lần. |
| GET /api/wallet/payments | Lịch sử giao dịch của người đăng nhập. |
| GET /api/rewards/me | Trả tiến độ và thời gian thưởng khả dụng. |
| POST /api/admin/chargers/{id}/status | Quản trị viên đổi tình trạng và ghi lý do. |
| PATCH /api/chargers/{id} | Quản trị viên cập nhật trạng thái trụ qua cùng bộ xử lý. |

[OpenAPI chạy tại máy dev](http://localhost:5173/api/docs) mô tả cả các thao tác quản trị. Đăng ký hoặc đăng nhập qua POST /api/auth/register và /api/auth/login với username, password. Dùng access_token làm Bearer token. GET /api/auth/me trả số dư và hai bộ đếm theo giây.

- UC01 nhận q và cặp lat, lon tùy chọn. Kết quả có tọa độ được xếp từ gần đến xa.
- UC02 nhận charger_id, start_time, end_time theo ISO 8601 có múi giờ; từ chối thời điểm không có múi giờ. Mặc định đặt trước ít nhất một giờ, thời lượng 15 phút đến 24 giờ. Giới hạn này chỉ áp dụng cho lịch.
- UC04 nhận charger_id. GET /api/sessions/{id} và GET /api/sessions/me trả deadline dự kiến cùng deadline_reason (funds hoặc handover) khi đang sạc. Khi chốt, reason là manual, handover, funds hoặc fault.
- UC06 nhận amount nguyên theo đồng từ 1 đến 100.000.000. Trình duyệt mở url do backend cấp. Cổng gửi reference, amount, status và signature HMAC-SHA256 của reference:amount:status. Chỉ pending có thể chuyển sang kết quả cuối.
- UC07 dùng GET /api/reservations/me, /api/sessions/me và hai API ví, thưởng trong bảng.
- UC09 nhận status offline hoặc available cùng reason. POST /api/admin/chargers/{id}/status dùng cùng bộ xử lý.
- Lỗi 401 khi chưa đăng nhập, 402 khi thiếu nguồn chi trả, 403 khi không có quyền, 409 khi xung đột và 422 khi dữ liệu sai. Lỗi kiểm tra dữ liệu trả JSON có detail là thông báo tiếng Việt; xung đột lịch trả khoảng giờ giao nhau và lỗi thiếu cọc nêu khoản tiền còn thiếu.

## Tuyến đường đến trạm

API tuyến đường công khai, nhận `lat`, `lon` bắt buộc là tọa độ xuất phát và lấy tọa độ đích từ trạm. Tọa độ trả về theo thứ tự `[lat, lon]`.

- `coordinates` là các điểm trên đường ô tô; `origin`, `destination` là vị trí thực tế.
- `distance_m` là độ dài đường ô tô. `origin_access_m`, `destination_access_m` là khoảng cách thẳng từ vị trí thực tế đến mạng đường; `access_distance_m` là tổng hai đoạn này, không nằm trong `distance_m`.
- `steps` gồm tên đường `name` và độ dài `distance_m`. Giao diện gộp các đoạn không tên vào đường lân cận khi hiển thị.
- 404 khi không có trạm hoặc không tìm được tuyến; 422 khi tọa độ không hợp lệ hoặc vượt giới hạn ngoài vùng Hà Nội; 503 khi nguồn Overpass không sẵn sàng.

Backend dùng dữ liệu Hà Nội đóng gói hoặc truy vấn Overpass ngoài vùng này, với giới hạn 35 km đường chim bay và chênh lệch kinh độ tối đa 0,5 độ. Xem [nguồn và giấy phép](../backend/app/data/README.md) và [mô tả định tuyến](../README.md).
