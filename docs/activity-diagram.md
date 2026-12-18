# Quy trình nghiệp vụ và BPMN

## 2.1. Cơ cấu tổ chức và trách nhiệm

Đơn vị vận hành quản lý nhiều trạm. Quản trị viên phụ trách cấu hình trạm, đơn giá, tình trạng trụ và xác nhận khắc phục sự cố. Tài xế sử dụng dịch vụ theo tài khoản cá nhân. Đối tác thanh toán xác nhận lệnh nạp, còn đơn vị vận hành chịu trách nhiệm về số dư và các khoản hoàn.

## 2.2. Các quy trình nghiệp vụ

Hai làn dưới đây chia trách nhiệm giữa tài xế và CSMS. Sự kiện bắt đầu giả định tài xế đã đăng nhập. Cổng hình thoi chọn một nhánh theo kết quả kiểm tra.

![Hình 2.1. Quy trình đặt trước và sử dụng trụ khi chủ lịch đến đúng hẹn](figures/79.png)

Hình 2.1. Quy trình đặt trước và sử dụng trụ khi chủ lịch đến đúng hẹn

## Nhánh thay thế và ngoại lệ

Nếu trụ đã có lịch giao nhau hoặc ví thiếu tiền, hệ thống trả lý do cụ thể. Tài xế có thể chọn giờ khác hoặc nạp ví và gửi yêu cầu mới. Mỗi lần gửi lại đều phải kiểm tra lịch tại thời điểm xử lý.

Tài xế sạc trực tiếp đi thẳng đến bước kiểm tra quyền mở phiên. Khi một lịch đang có hiệu lực, trụ có thể chưa cấp điện nhưng vẫn được giữ riêng cho chủ lịch. Nếu chủ lịch vắng mặt suốt khung giờ, hệ thống xử lý theo quy tắc vắng mặt ở chương 3.

Khi có sự cố, quy trình quyết toán thông thường nhường chỗ cho xử lý miễn phí và khôi phục quyền lợi. Sơ đồ trạng thái ở chương 4 mô tả các kết quả kết thúc loại trừ nhau.
