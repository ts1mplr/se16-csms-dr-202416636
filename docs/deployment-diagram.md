# Các thành phần triển khai

## 5.1. Cấu trúc mã nguồn và thành phần triển khai

~~~mermaid
flowchart LR
    UI["React · api/client.ts"] -->|"HTTP /api/*"| R["FastAPI · routers và dependency"]
    R --> S["services"]
    R --> Q["db/queries"]
    S --> Q
    Q --> M["SQLAlchemy models"]
    T["ticker"] --> S
    R --> DTO["schemas"]
~~~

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

~~~mermaid
flowchart LR
    Browser["Trình duyệt"]
    subgraph Compose["Mạng Docker Compose"]
        Front["frontend · Nginx + React"]
        API["backend · FastAPI + ticker"]
        DB[("db · PostgreSQL 18")]
        GW["gateway · FastAPI mô phỏng"]
        Front -->|"/api/* · cổng 8000"| API
        API -->|"SQL · cổng 5432"| DB
        GW -->|"POST /api/wallet/webhook"| API
    end
    Browser -->|"HTTP 5173 ở dev"| Front
    Browser -->|"Mở URL thanh toán · HTTP 8090 ở dev"| GW
    GW -.->|"Liên kết về /profile"| Browser
~~~

Hình 5.2 mô tả các kết nối trên stack dev. Trên môi trường từ xa, trình duyệt mở frontend và gateway qua URL HTTPS. Xem [cấu hình và trình tự triển khai](deployment-guide.md).
