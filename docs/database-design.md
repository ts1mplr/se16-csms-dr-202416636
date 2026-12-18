# Dữ liệu nghiệp vụ

## Thiết kế dữ liệu và giao diện dịch vụ

Thiết kế đề xuất dùng sáu bảng tương ứng với sáu lớp miền. Khóa ngoại bắt buộc gắn từng phiên với chủ tài khoản. Các quan hệ tùy chọn được thể hiện bằng khóa ngoại có thể để trống.

| Bảng | Khóa và ràng buộc chính |
|---|---|
| stations | id là khóa chính. Giá theo giờ dương. Lưu địa chỉ và tọa độ. |
| chargers | station_id tham chiếu trạm. Cặp station_id và code duy nhất. |
| reservations | user_id và charger_id bắt buộc. Giờ kết thúc sau giờ bắt đầu. Loại trừ khoảng thời gian giao nhau theo tài khoản và theo trụ cho lịch còn giữ chỗ. |
| sessions | user_id và charger_id bắt buộc. reservation_id tùy chọn và duy nhất khi có giá trị. Hai chỉ mục duy nhất có điều kiện cho tài khoản và trụ khi phiên đang chạy. |
| users | Số dư ví, thưởng và thời gian tích lũy không âm. Sau quyết toán, phần tích lũy còn dưới 300 phút. |
| wallet_transactions | user_id bắt buộc. Liên kết lịch hoặc phiên theo loại. Mã lệnh ngoài duy nhất. Ràng buộc theo loại và mã nghiệp vụ ngăn hoàn trùng. |
