# Giao diện dịch vụ

## Hợp đồng API đề xuất

| Phương thức và đường dẫn | Dữ liệu vào và kết quả chính |
|---|---|
| GET /api/stations | Vị trí hoặc địa chỉ. Trả trạm và giá. |
| GET /api/stations/{id} | Trả trụ, trạng thái và lịch khả dụng. |
| POST /api/reservations | Trụ, giờ bắt đầu và kết thúc. Trả mã lịch và cọc. |
| POST /api/reservations/{id}/cancel | Kiểm tra chủ lịch, trả số tiền hoàn. |
| POST /api/sessions/start | Mã trụ. Trả phiên và thời điểm dừng dự kiến. |
| POST /api/sessions/{id}/stop | Trả biên nhận, phí, tiền hoàn và thưởng. |
| POST /api/wallet/topup | Số tiền. Trả mã lệnh và địa chỉ thanh toán. |
| POST /api/wallet/webhook | Nhận xác nhận từ cổng, xử lý một lần. |
| GET /api/wallet/payments | Lịch sử giao dịch của người đăng nhập. |
| GET /api/rewards/me | Trả tiến độ và thời gian thưởng khả dụng. |
| PATCH /api/chargers/{id} | Quản trị viên đổi tình trạng và ghi lý do. |

[OpenAPI chạy tại máy dev](http://localhost:8000/api/docs) mô tả cả các thao tác quản trị. Đăng ký hoặc đăng nhập qua POST /api/auth/register và /api/auth/login với username, password. Dùng access_token làm Bearer token. GET /api/auth/me trả số dư và hai bộ đếm theo giây.

- UC01 nhận q và cặp lat, lon tùy chọn. Kết quả có tọa độ được xếp từ gần đến xa.
- UC02 nhận charger_id, start_time, end_time theo ISO 8601 có múi giờ. Mặc định đặt trước ít nhất một giờ, thời lượng 15 phút đến 24 giờ. Giới hạn này chỉ áp dụng cho lịch.
- UC04 nhận charger_id. GET /api/sessions/{id} trả deadline dự kiến. Khi chốt, reason là manual, handover, funds hoặc fault.
- UC06 nhận amount nguyên theo đồng. Trình duyệt mở url do backend cấp. Cổng gửi reference, amount, status và signature HMAC-SHA256 của reference:amount:status. Chỉ pending có thể chuyển sang kết quả cuối.
- UC07 dùng GET /api/reservations/me, /api/sessions/me và hai API ví, thưởng trong bảng.
- UC09 nhận status offline hoặc available cùng reason. POST /api/admin/chargers/{id}/status dùng cùng bộ xử lý.
- Lỗi 401 khi chưa đăng nhập, 402 khi thiếu nguồn chi trả, 403 khi không có quyền, 409 khi xung đột và 422 khi dữ liệu sai.
