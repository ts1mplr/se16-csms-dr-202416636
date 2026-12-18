# Tương tác giữa tác nhân và CSMS

## 3.3. Sơ đồ tuần tự hệ thống

Mỗi sơ đồ ở mục này coi CSMS là một đối tượng duy nhất. Mũi tên đi vào là yêu cầu từ tác nhân. Phản hồi thể hiện kết quả quan sát được tại ranh giới hệ thống.

![Hình 3.3. SSD tra cứu, đặt và hủy lịch](figures/144.png)

Hình 3.3. SSD tra cứu, đặt và hủy lịch

![Hình 3.4. SSD sạc trực tiếp và xem biên nhận](figures/146.png)

Hình 3.4. SSD sạc trực tiếp và xem biên nhận

## Các hợp đồng tra cứu, hủy và vận hành

| Thao tác | Điều kiện | Kết quả sau thao tác |
|---|---|---|
| CO01. Tìm trạm | Có địa chỉ hoặc tọa độ. | Trả danh sách phù hợp và lịch khả dụng. Không giữ trụ. |
| CO03. Hủy lịch | Đúng chủ, còn trước giờ hẹn. | Đóng lịch, giải phóng trụ và hoàn cọc theo BRL06. |
| CO07. Xem lịch sử | Có tài khoản đã xác thực. | Trả đúng các phiên và giao dịch của người gọi. |
| CO08. Cập nhật trụ | Quản trị viên có quyền, trụ đã tồn tại. | Ghi cấu hình mới, giữ dữ liệu giá lịch sử. |
| CO09. Báo sự cố | Quản trị viên xác nhận trụ hỏng. | Khóa trụ, đóng các phiên và lịch bị ảnh hưởng, hoàn đủ quyền lợi. |

![Hình 3.5. SSD nạp ví qua đối tác](figures/149.png)

Hình 3.5. SSD nạp ví qua đối tác

![Hình 3.6. SSD ngừng và mở lại trụ](figures/151.png)

Hình 3.6. SSD ngừng và mở lại trụ
