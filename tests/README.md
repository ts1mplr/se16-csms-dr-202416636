# Thư mục kiểm thử (`tests/`)

Thư mục này chứa bộ kiểm thử tự động thực thi trực tiếp trên backend FastAPI và PostgreSQL thật. Tài liệu tổng quan kiểm thử xem tại [`docs/test-overview.md`](../docs/test-overview.md) và báo cáo kết quả chạy xem tại [`docs/test-execution-report.md`](../docs/test-execution-report.md).

## Cấu trúc

- `tests/smoke/test_csms_e2e.py`: kiểm thử đơn vị hàm tính tiền (`pricing.py`) và kiểm thử tích hợp qua HTTP API (`httpx.AsyncClient` + ASGI `lifespan`) cho các luồng Auth, Wallet, Stations, Reservations, Sessions (User & Guest), và Admin.

## Cách chạy

Yêu cầu: Python 3.12, đã cài dependencies trong `backend/requirements.txt` cùng `pytest` và `httpx`, và có sẵn PostgreSQL trống (ví dụ container Postgres ở cổng `5433`).

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt pytest httpx

DATABASE_URL="postgresql+asyncpg://csms:csms@localhost:5433/csms" \
ADMIN_PASSWORD="123456" \
  .venv/bin/pytest ../tests/smoke/test_csms_e2e.py -v
```
