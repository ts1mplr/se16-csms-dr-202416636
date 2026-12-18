# Bài toán và phạm vi

## 1.1. Hiện trạng và nhu cầu

Tài xế ở chung cư thường phải tranh thủ sạc xe giữa hai chuyến đi. Khi chỉ thấy trạng thái hiện tại của trụ, họ khó biết liệu trụ còn trống vào lúc đến. Người vận hành cũng khó hẹn giờ cho khách tiếp theo vì chưa có mốc bàn giao rõ ràng.

| Bên liên quan | Khó khăn hiện tại | Kết quả mong muốn |
|---|---|---|
| Tài xế có lịch trình | Có thể phải chờ dù đã chọn trạm từ trước. | Giữ được một trụ cụ thể trong giờ hẹn và biết trước tiền cọc. |
| Tài xế đến trực tiếp | Thấy trụ rảnh nhưng chưa biết có thể sạc bao lâu. | Biết giờ phải nhường trụ, chi phí và thời lượng còn dùng được. |
| Người vận hành | Khó xử lý đồng thời lượt đang sạc và các lịch bị ảnh hưởng khi trụ hỏng. | Dừng đúng phiên, trả lại quyền lợi và khóa trụ cho đến khi khắc phục. |

## 1.2. Quy trình hiện tại (AS-IS)

Tài xế chọn trạm theo lộ trình, đến nơi và kiểm tra từng trụ. Nếu hết chỗ, họ phải chờ hoặc chuyển trạm. Khi có trụ, họ sạc đến lúc đủ nhu cầu rồi trả tiền theo thời gian. Điểm khó dự báo nằm giữa lúc quyết định đi và lúc thực sự có thể bắt đầu sạc.

## 1.3. Quy trình đề xuất (TO-BE)

Tài xế xem lịch từng trụ rồi chọn đặt trước hoặc sạc ngay. Đặt trước tạo quyền ưu tiên sau khi thu đủ cọc. Sạc ngay tận dụng thời gian còn trống. Cả hai cách đều dẫn tới một phiên có chủ sở hữu, một mốc dừng và một lần quyết toán.

Ví dụ, Lan giữ trụ A từ 14:00 đến 15:00. Minh đến lúc 13:50 và được báo còn 10 phút. Đúng 14:00, hệ thống chốt phiên của Minh. Chỉ Lan có quyền bắt đầu trong giờ giữ chỗ. Việc mở phiên vẫn cần yêu cầu của Lan.

## 1.4. Phạm vi

CSMS quản lý trạm, trụ, lịch, phiên, ví và phút thưởng. Cổng thanh toán xác nhận tiền nạp. Trụ thực hiện cấp hoặc ngắt điện. Mô hình tính tiền theo thời gian và đơn giá giờ của trạm. Việc đo điện năng và giao thức điều khiển thiết bị nằm ngoài phạm vi phân tích này.

## 1.5. Mục tiêu và giải pháp sơ bộ

Tài xế dùng trình duyệt trên điện thoại để xem lịch, giữ chỗ, nạp ví và kiểm tra chi phí. Nhân viên vận hành dùng giao diện quản trị để cập nhật trụ. Máy chủ chịu trách nhiệm xác định quyền sử dụng tại thời điểm xử lý, kể cả khi nhiều người cùng nhìn thấy một khoảng trống.

Giá trị đối với đơn vị vận hành là có thể dành trụ cho người đã đặt và phục vụ thêm lượt ngắn trước giờ hẹn. Có thể đánh giá hiệu quả bằng thời gian chờ, tỷ lệ bàn giao đúng giờ và số phút trụ hoạt động mỗi ngày. Cần dữ liệu vận hành thực tế để đo các chỉ số này.

## 1.6. Các chức năng chính và môi trường sử dụng

| Thời điểm | Việc tài xế cần làm | Thông tin CSMS cung cấp |
|---|---|---|
| Trước chuyến đi | So sánh trạm trên lộ trình và chọn giờ phù hợp. | Địa chỉ, đơn giá, khoảng trống, tiền cần cọc và điều kiện hủy. |
| Khi tới trạm | Xác định đúng trụ, đăng nhập và bắt đầu sạc. | Quyền sử dụng, số dư, thời gian thưởng và giờ phải bàn giao. |
| Trong phiên | Theo dõi phí và quyết định dừng hoặc nạp thêm. | Thời gian đã sạc, phí dự kiến và thời hạn do số dư hoặc lịch kế tiếp. |
| Sau phiên | Kiểm tra biên nhận và đối chiếu giao dịch. | Thời lượng thực trả, khoản hoàn hoặc thu thêm và mốc thưởng tiếp theo. |

## 1.7. Tiêu chí đánh giá giải pháp

Một lượt đặt hợp lệ phải bảo đảm được quyền mở phiên cho đúng chủ lịch khi trụ hoạt động. Một lượt sạc trực tiếp phải kết thúc đúng thời điểm cần bàn giao. Với mỗi biên nhận, tài xế có thể dùng thời lượng và đơn giá để tính lại số tiền đã trả.
