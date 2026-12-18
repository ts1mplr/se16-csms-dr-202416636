# Kiến trúc và điều phối

## 4.1.1. Kiến trúc logic

~~~mermaid
flowchart LR
    Web["React / TypeScript"] -->|"JSON qua Nginx"| API["FastAPI · xác thực và phân quyền"]
    API --> S["Dịch vụ nghiệp vụ"]
    API -->|"Đọc dữ liệu"| Q["Truy vấn SQLAlchemy"]
    S --> Q
    T["Ticker"] --> S
    Q --> P[("PostgreSQL")]
    S -->|"Phiên đã commit"| O["Observer ghi log"]
    Web -->|"Mở URL thanh toán"| G["Gateway mô phỏng"]
    G -->|"Webhook kết quả"| API
~~~

Hình 4.1. Luồng yêu cầu trong CSMS và ranh giới với cổng thanh toán

Ứng dụng gửi yêu cầu HTTP dưới dạng JSON. API xác thực người gọi, kiểm tra quyền và chuyển dữ liệu cho dịch vụ khi cần thực thi nghiệp vụ. Frontend mở URL thanh toán do backend trả. Gateway gửi kết quả qua webhook; backend mới cập nhật sổ ví.

## Điều phối theo thời gian

Mỗi lần mở phiên, đặt lịch mới, hủy lịch hoặc thay đổi số dư, dịch vụ cập nhật mốc dừng dự kiến. Bộ định thời gọi lại cùng thao tác chốt mà API sử dụng. Trước khi chốt, dịch vụ đọc lại trạng thái đã khóa để loại bỏ một mốc dừng cũ nếu tài xế vừa nạp thêm tiền.

Khi tài xế đặt một lịch khác trong lúc đang sạc, dịch vụ tính phần phí hiện tại đã phát sinh trước khi cho phép dùng ví để cọc. Điều này ngăn một khoản tiền đồng thời bảo đảm cho hai nghĩa vụ.

## 4.1.2. Kiến trúc triển khai

Trình duyệt tải ứng dụng từ máy chủ giao diện. Nginx chuyển tiếp yêu cầu API tới tiến trình FastAPI. Chỉ dịch vụ phía máy chủ truy cập PostgreSQL. Cổng nạp tiền giao tiếp với máy chủ thông qua địa chỉ nhận kết quả. Sơ đồ các nút triển khai ở mục 5.2.
