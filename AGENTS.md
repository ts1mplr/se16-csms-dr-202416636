# Quy ước làm việc với CSMS

Đọc [quy tắc](docs/product-backlog.md), [UC01–09](docs/use-case-diagram.md) và [ma trận](docs/traceability-matrix.md) trước khi sửa. UC là mục tiêu tác nhân. BRL là điều kiện chi phối các mục tiêu đó.

- React TypeScript ở frontend/app/src dùng api/client.ts. Hiển thị giá trị do API trả, chỉ ước tính trên trình duyệt. Không tự cấp thưởng, xác nhận tiền hay tạo phiên ẩn danh.
- FastAPI ở backend/app. Router dùng DbSession, CurrentUser hoặc CurrentAdmin. Dùng SQLAlchemy async, tập trung truy vấn tại db/queries. Bao thao tác ghi trong transaction(db). Dùng synchronize trước khi đổi quyền sạc hay nguồn chi trả. Không commit giữa các bước quyết toán.
- PostgreSQL lưu TIMESTAMPTZ, thời lượng theo giây, ví theo đồng. Giữ đồng bộ ORM, DDL, Alembic và dữ liệu mẫu. Một phiên chỉ chốt một lần qua settle_session. Gateway độc lập chỉ gọi webhook nạp tiền, không đọc database.
- Cập nhật tài liệu, kiểu TypeScript và kiểm thử cùng thay đổi. Chạy [bộ kiểm tra](tests/README.md). Giữ bí mật ngoài Git. Không xóa volume khi chưa có yêu cầu.
