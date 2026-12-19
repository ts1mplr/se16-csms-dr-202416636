# Bằng chứng chạy tích hợp

Ngày 19/12/2026, working tree dựa trên Git `3dd2905`, Docker Compose với PostgreSQL 18. Lần chạy ASGI dùng schema thử riêng; gateway dùng database dev và tạo một tài khoản thử cùng các lệnh nạp mô phỏng. Các thay đổi tài liệu chưa commit không ảnh hưởng mã kiểm thử.

Sau khi khởi tạo database, chạy nội dung `tests/smoke/test_csms_e2e.py` trong container backend. Mã thoát 0 và các dòng tổng kết:

```text
Schema guard OK: missing sessions.processed_at rejected
Seed OK: only admin and demo accounts, idempotent
TC01, TC02, TC06: station, login, funding, booking limits
TC03–05, TC07, TC17: concurrency, adjacency, both cancellation rates, ownership
TC08–10: short gap, exact cutoff, overtime, no-show
TC11–14: bonus-only, multiple milestones, duplicate settlement and webhook
TC15–16: incident, full restoration and reopening
Observer OK: 9 committed settlements, no duplicates
```

Sau khi dựng stack, chạy `tests/smoke/gateway.py` trong backend. Mã thoát 0:

```text
cancelled OK
failed OK
success OK
```

[Lệnh chạy lại và điều kiện](../../tests/README.md) · [Ca tích hợp](../integration-test-cases.md). Đầu ra này không chứng minh các ca giao diện hay tuyến đường thủ công.
