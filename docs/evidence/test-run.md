# Bằng chứng chạy tích hợp

Ngày 23/12/2026, kiểm thử trên working tree tại thời điểm chạy với Docker Compose và PostgreSQL 18 (HEAD là `2f99335`). Lần chạy ASGI dùng schema thử riêng; gateway dùng database dev và tạo một tài khoản thử cùng các lệnh nạp mô phỏng. Kết quả áp dụng cho working tree tại thời điểm kiểm thử, gồm các thay đổi chưa commit.

Sau khi khởi tạo database, chạy nội dung `tests/smoke/test_csms_e2e.py` trong container backend. Mã thoát 0 và các dòng tổng kết:

```text
Schema guard OK: missing sessions.processed_at rejected
Seed OK: only admin and demo accounts, idempotent
TC01, TC02, TC06: station, login, funding, booking limits
TC03–05, TC07, TC17: concurrency, adjacency, both cancellation rates, ownership
TC08–10: short gap, exact cutoff, overtime, no-show
TC11–14: bonus-only, multiple milestones, duplicate settlement and webhook
TC15–16: incident, full restoration and reopening
Admin concurrency and reservation price snapshot OK
Observer OK: 10 committed settlements, no duplicates
```

Sau khi dựng stack, chạy `tests/smoke/gateway.py` trong backend. Mã thoát 0:

```text
cancelled OK
failed OK
success OK
```

[Lệnh chạy lại và điều kiện](../../tests/README.md) · [Ca tích hợp](../integration-test-cases.md). Đầu ra ASGI/gateway không thay thế ca UI và tuyến đường thủ công.

## Các bộ kiểm tra khác ngày 23/12/2026

- Backend unit: Ran 24 tests, OK.
- Frontend unit trong build Docker: tests 4, pass 4, fail 0. TypeScript và Vite build thành công.
- Smoke trình duyệt: msedge UI OK, gồm đặt và hủy trên 375 px, mô phỏng mất mạng, mở lại phiên, xác nhận dừng và sự cố.
- Lược đồ: chạy Alembic upgrade head trên một database thử độc lập và init.sql trên database thử thứ hai. So sánh sáu bảng nghiệp vụ bằng SQLAlchemy inspector, gồm tên/kiểu/nullable của cột, PK, FK, unique, check, index và tùy chọn index. Kết quả khớp, hai database thử đã được dọn riêng.
- Docker Compose dev và production config --quiet thành công, API health qua Nginx trả status ok.
