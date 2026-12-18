# Các thành phần triển khai

## 5.1. Cấu trúc mã nguồn và thành phần triển khai

![Hình 5.1. Các gói ứng dụng và phụ thuộc theo hợp đồng API](figures/210.png)

Hình 5.1. Các gói ứng dụng và phụ thuộc theo hợp đồng API

Frontend sử dụng cấu trúc dữ liệu do API công bố. Các bộ định tuyến chuyển yêu cầu cho dịch vụ. Dịch vụ sử dụng lớp truy vấn và mô hình ánh xạ để lưu dữ liệu. Tác vụ ticker kiểm tra mốc thời gian của từng trụ.

| Vị trí trong dự án | Vai trò |
|---|---|
| frontend/nginx.conf | Phục vụ giao diện và chuyển yêu cầu tới máy chủ API. |
| backend/app/routers | Phân tuyến xác thực, trạm, lịch, phiên, ví và quản trị. |
| backend/app/services | reservation_service.py quản lý lịch. session_service.py xử lý phiên. pricing.py và refund.py tính các khoản phí và hoàn. |
| backend/app/models và db | Ánh xạ dữ liệu và tổ chức truy vấn PostgreSQL. |
| compose.prod.yaml | Khai báo các dịch vụ db, backend, gateway và frontend cùng quan hệ khởi động. |

## 5.2. Các nút triển khai

![Trình duyệt, Nginx, FastAPI, PostgreSQL và gateway](figures/216.png)

Hình 5.2 mô tả luồng trên stack dev. Với môi trường từ xa, trình duyệt vào frontend và gateway qua URL HTTPS. Các kết nối FastAPI–PostgreSQL và gateway–webhook đi trong mạng Compose. Xem [cấu hình và trình tự triển khai](deployment-guide.md).
