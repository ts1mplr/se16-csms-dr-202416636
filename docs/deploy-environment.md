# Môi trường Deploy — CSMS

Tài liệu này mô tả chi tiết **môi trường triển khai (Deploy Environment)** của hệ thống CSMS (Dòng 37 checklist bàn giao), bao gồm cấu hình Docker Compose cục bộ, đóng gói container, biến môi trường, múi giờ/bảo mật và môi trường phát triển/kiểm thử.

> Hướng dẫn thao tác từng bước khi build và demo xem thêm tại [`docs/build.md`](./build.md) và [`docs/demo-and-accounts.md`](./demo-and-accounts.md).

---

## 1. Tổng quan các môi trường

| Môi trường | Phạm vi | Cách vận hành | Trạng thái |
| --- | --- | --- | --- |
| **Public Cloud** *(môi trường bàn giao chính)* | Server Linux công khai, domain riêng, HTTPS | <https://csms.anhduclee.io.vn> — Nginx reverse proxy `/api/` → backend, frontend SPA tĩnh | ✅ **Đã triển khai & đang phục vụ** (`/api/health` → `{"status":"ok"}`) |
| **Local Docker Compose** *(dự phòng / phát triển)* | 3 container (`db`, `backend`, `frontend`) trên Docker Desktop / Docker Engine | `docker compose up --build -d` theo [`compose.yaml`](../compose.yaml) | Đã đóng gói & kiểm chứng |
| **Local Dev** *(không qua container cho BE/FE)* | Chạy trực tiếp Python `fastapi dev` (`:8001`) + Vite dev server (`:5173`) | Kết hợp với PostgreSQL cục bộ hoặc container `db` | Đã cấu hình sẵn |
| **CI/CD** | Chưa dựng pipeline tự động (GitHub Actions / GitLab CI) | Kiểm tra thủ công qua [`Makefile`](../Makefile) và [`scripts/build.ps1`](../scripts/build.ps1) | Ngoài phạm vi hiện tại |

### 1.1 Môi trường public (bàn giao)

| Thành phần | Giá trị |
| --- | --- |
| **Domain** | `csms.anhduclee.io.vn` (HTTPS) |
| **Frontend** | React SPA tĩnh (build `vite`), phục vụ qua Nginx |
| **Backend** | FastAPI + Uvicorn, chạy sau Nginx reverse proxy `/api/` → `backend:8000` |
| **Database** | PostgreSQL, volume riêng trên server, **không mở cổng ra Internet** |
| **Kiểm chứng** | <https://csms.anhduclee.io.vn/api/health> → `{"status":"ok"}`; <https://csms.anhduclee.io.vn/api/stations> → 14 trạm / 38 trụ |

> **Vì sao không cần cấu hình CORS cho môi trường public:** Frontend và Backend cùng một origin
> (`https://csms.anhduclee.io.vn`), mọi lời gọi `/api/*` đều đi qua Nginx proxy nên là same-origin.
> CORS chỉ cần thiết cho môi trường dev/local với cổng khác nhau.

---

## 2. Cấu hình môi trường Docker Compose (`compose.yaml`)

### 2.1 Thành phần container & Runtime

| Service | Image / Dockerfile | Runtime & Công cụ | Cổng | Lưu trữ & Khởi tạo |
| --- | --- | --- | --- | --- |
| **`db`** | `postgres:18-alpine` | PostgreSQL 18, kiểm tra sẵn sàng bằng `pg_isready` (`interval: 5s`, `timeout: 5s`, `retries: 12`) | `5432` *(chỉ nội bộ Docker)* | Volume `db_data:/var/lib/postgresql` |
| **`backend`** | [`backend/Dockerfile`](../backend/Dockerfile) | Base `python:3.12-slim`, cài `curl` + thư viện trong [`requirements.txt`](../backend/requirements.txt) (`fastapi[standard]`, `sqlalchemy[asyncio]`, `asyncpg`, `pwdlib[argon2]`, `python-jose[cryptography]`), chạy `fastapi run app/main.py` | `8000:8000` | Tự tạo 6 bảng + chạy `seed_all()` khi khởi động; phụ thuộc `db` (`service_healthy`) |
| **`frontend`** | [`frontend/Dockerfile`](../frontend/Dockerfile) | Multi-stage: `node:22-alpine` (`npm ci && npm run build`) → `nginx:alpine` dùng [`nginx.conf`](../frontend/nginx.conf) | `5173:80` | Phục vụ `/usr/share/nginx/html`, SPA fallback `index.html`, proxy `/api/` → `http://backend:8000` |

### 2.2 Chính sách khởi động & chịu lỗi
- Cả 3 service trong [`compose.yaml`](../compose.yaml) đều đặt `restart: unless-stopped`.
- Backend có cơ chế retry kết nối DB trong `_init_database()` ([`backend/app/main.py`](../backend/app/main.py)): thử tối đa `10` lần, cách nhau `2 giây` trước khi raise lỗi.

---

## 3. Biến môi trường & Cấu hình mặc định

Tệp mẫu nằm tại [`.env.example`](../.env.example), được nạp bởi [`backend/app/config.py`](../backend/app/config.py) (`Settings(BaseSettings)`) và `compose.yaml` (`env_file: - .env`).

| Biến môi trường | Giá trị `.env.example` (Docker) | Giá trị fallback `config.py` (Dev) | Ý nghĩa |
| --- | --- | --- | --- |
| `POSTGRES_DB` | `csms` | — *(dùng cho container `db`)* | Tên database PostgreSQL |
| `POSTGRES_USER` | `postgres` | — *(dùng cho container `db`)* | Tên tài khoản PostgreSQL |
| `POSTGRES_PASSWORD` | `secret` | — *(dùng cho container `db`)* | Mật khẩu PostgreSQL |
| `DATABASE_URL` | `postgresql+asyncpg://postgres:secret@db:5432/csms` | `postgresql+asyncpg://csms:csms@localhost:5433/csms` | Chuỗi kết nối async SQLAlchemy |
| `JWT_SECRET` | `9f86d08188...` | `dev-secret-doi-khi-chay-that` | Khóa bí mật ký JWT & HMAC `guest_token` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `720` | `720` | Thời hạn access token (12 giờ) |
| `TICK_INTERVAL_SECONDS` | `5` | `5` | Chu kỳ chạy background `ticker_loop` (giây) |
| `CORS_ORIGINS` | `http://localhost:5173` | `http://localhost:5174,http://localhost:5173` | Danh sách origin được phép gọi CORS |
| `ADMIN_USERNAME` | `admin` | `admin` | Tên đăng nhập Admin seed tự động |
| `ADMIN_PASSWORD` | `123456` | `admin123` | Mật khẩu Admin seed tự động |
| `MIN_RESERVATION_MINUTES` | *(mặc định)* | `15` | Thời lượng đặt trước tối thiểu (phút) |
| `MAX_RESERVATION_HOURS` | *(mặc định)* | `24` | Thời lượng đặt trước tối đa (giờ) |
| `GUEST_BLOCK_MINUTES` | *(mặc định)* | `15` | Ngưỡng chặn khách vãng lai trước lịch đặt kế tiếp (phút) |

> **Lưu ý cấu hình:** Khi chạy Docker Compose, bắt buộc tạo `.env` từ `.env.example` trước (`Copy-Item .env.example .env` hoặc `cp .env.example .env`) để `db` và `backend` dùng chung thông số `POSTGRES_USER`/`POSTGRES_PASSWORD`/`DATABASE_URL`.
>
> **Trên môi trường public** (`csms.anhduclee.io.vn`): `CORS_ORIGINS` không cần thiết vì Frontend và
> Backend cùng origin qua Nginx proxy. `DATABASE_URL` trỏ tới PostgreSQL trên server; `JWT_SECRET` và
> `ADMIN_PASSWORD` **phải được đổi khỏi giá trị mặc định** trước khi công khai.

---

## 4. Môi trường phát triển cục bộ & Kiểm thử

- **Backend local (`fastapi dev`):** Python 3.12, tạo `.venv` trong `backend/` hoặc gốc repo; chạy `fastapi dev app/main.py --port 8001`.
- **Frontend local (`vite`):** [`frontend/app/vite.config.ts`](../frontend/app/vite.config.ts) cấu hình `server.host = true` và proxy `/api` → `http://localhost:8001`.
- **Kiểm thử tự động (`pytest`):** [`tests/smoke/test_csms_e2e.py`](../tests/smoke/test_csms_e2e.py) mặc định khởi động Uvicorn ở cổng `8011` (`CSMS_TEST_PORT`), `TICK_INTERVAL_SECONDS=2` và kết nối PostgreSQL qua `DATABASE_URL` (mặc định `postgresql+asyncpg://csms:csms@localhost:5433/csms`).
- **Quy ước thời gian & tiền tệ:** Toàn bộ cột thời gian ở DB lưu dạng `TIMESTAMPTZ` theo **UTC** (`deps.utcnow()`), Frontend hiển thị theo giờ địa phương (`vi-VN`); mọi giao dịch tiền tệ dùng đơn vị **VND**.
