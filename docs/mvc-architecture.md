# Kiến trúc và điều phối

## 4.1.1. Kiến trúc logic

![Hình 4.1. Luồng yêu cầu trong CSMS và ranh giới với cổng thanh toán](figures/156.png)

Hình 4.1. Luồng yêu cầu trong CSMS và ranh giới với cổng thanh toán

Ứng dụng gửi yêu cầu HTTP dưới dạng JSON. API xác thực người gọi, kiểm tra quyền và chuyển dữ liệu cho dịch vụ. Dịch vụ áp dụng quy tắc nghiệp vụ, truy cập PostgreSQL qua SQLAlchemy rồi trả kết quả theo đường ngược lại. Khi không cần nạp ví, quy trình đặt lịch và quyết toán chỉ sử dụng dữ liệu nội bộ.

## Điều phối theo thời gian

Mỗi lần mở phiên, đặt lịch mới, hủy lịch hoặc thay đổi số dư, dịch vụ cập nhật mốc dừng dự kiến. Bộ định thời gọi lại cùng thao tác chốt mà API sử dụng. Trước khi chốt, dịch vụ đọc lại trạng thái đã khóa để loại bỏ một mốc dừng cũ nếu tài xế vừa nạp thêm tiền.

Khi tài xế đặt một lịch khác trong lúc đang sạc, dịch vụ tính phần phí hiện tại đã phát sinh trước khi cho phép dùng ví để cọc. Điều này ngăn một khoản tiền đồng thời bảo đảm cho hai nghĩa vụ.

## 4.1.2. Kiến trúc triển khai

Trình duyệt tải ứng dụng từ máy chủ giao diện. Nginx chuyển tiếp yêu cầu API tới tiến trình FastAPI. Chỉ dịch vụ phía máy chủ truy cập PostgreSQL. Cổng nạp tiền giao tiếp với máy chủ thông qua địa chỉ nhận kết quả. Sơ đồ các nút triển khai ở mục 5.2.
