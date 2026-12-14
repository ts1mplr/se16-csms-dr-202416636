# Deployment Guide — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện — Giả lập)

> Tài liệu này hướng dẫn **triển khai, cấu hình môi trường, vận hành và kiểm tra sau triển khai** cho hệ thống **CSMS** (Dòng 35 checklist), bám sát cấu hình thực tế tại [`compose.yaml`](../compose.yaml), [`.env.example`](../.env.example), [`backend/Dockerfile`](../backend/Dockerfile), [`frontend/Dockerfile`](../frontend/Dockerfile) và [`frontend/nginx.conf`](../frontend/nginx.conf).

---

## 0. Trạng thái triển khai hiện tại

Hệ thống **đã được triển khai công khai** trên Internet:

| Hạng mục | Giá trị |
| --- | --- |
| **Link demo** | <https://csms.anhduclee.io.vn> |
| **Health check** | <https://csms.anhduclee.io.vn/api/health> → `{"status":"ok"}` |
| **Kiểm chứng dữ liệu** | <https://csms.anhduclee.io.vn/api/stations> → 14 trạm / 38 trụ `available` |
| **HTTPS** | Đã bật (chứng chỉ hợp lệ) |
| **Kiến trúc** | Nginx phục vụ SPA tĩnh + reverse proxy `/api/` → backend FastAPI; PostgreSQL chạy nội bộ, không mở cổng |

Để triển khai lại từ đầu (máy chủ khác), làm theo mục 2–6 dưới đây. Với môi trường public, cần thêm
một lớp Nginx/Traefik phía trước ánh xạ domain `csms.anhduclee.io.vn` (cổng 443) tới container
`frontend`, do `compose.yaml` mặc định mở `5173:80`.

---

## 1. Kiến trúc triển khai

Hệ thống gồm **3 container** giao tiếp trong cùng Docker network mặc định:

| Service | Image / Build | Cổng Host → Container | Vai trò |
| --- | --- | --- | --- |
| **`db`** | `postgres:18-alpine` | Nội bộ `:5432` *(không mở ra host)* | Lưu trữ 6 bảng PostgreSQL trên volume `db_data` (`/var/lib/postgresql`), có `healthcheck` mỗi `5s` |
| **`backend`** | `./backend` (Python 3.12 + FastAPI) | `8000:8000` | REST API, khởi tạo bảng + seed idempotent khi startup, chạy `ticker` mỗi `5s` |
| **`frontend`** | `./frontend/app` (Node build → Nginx) | `5173:80` | Phục vụ static SPA + reverse proxy `/api/` → `http://backend:8000` |

> **Trên môi trường public**, cổng host `5173` được ánh xạ tới domain `https://csms.anhduclee.io.vn`
> qua một reverse proxy có TLS. Cách khuyến nghị để dùng cổng chuẩn:
> ```bash
> # ví dụ map thẳng cổng 80 của host bằng override file
> echo 'services: { frontend: { ports: ["80:80"] } }' > compose.override.yaml
> docker compose up -d
> ```

---

## 2. Yêu cầu trước khi triển khai

- **Docker Engine** & **Docker Compose v2** (đã kiểm chứng trên Docker Desktop `29.10.1` / Compose `v5.8.1`).
- Cổng trống trên máy chủ/local: **`5173`** (Frontend) và **`8000`** (Backend API) — hoặc `80`/`443` nếu đặt sau reverse proxy.

---

## 3. Cấu hình biến môi trường (`.env`)

Tạo file `.env` từ `.env.example` ở thư mục gốc:

```bash
# Linux / macOS
cp .env.example .env
```

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

### Bảng tham số cấu hình

| Biến môi trường | Giá trị mặc định (`.env.example`) | Ý nghĩa |
| --- | --- | --- |
| `POSTGRES_DB` | `csms` | Tên database PostgreSQL |
| `POSTGRES_USER` | `postgres` | Tên user PostgreSQL |
| `POSTGRES_PASSWORD` | `secret` | Mật khẩu PostgreSQL *(cần đổi khi deploy thật)* |
| `DATABASE_URL` | `postgresql+asyncpg://postgres:secret@db:5432/csms` | Chuỗi kết nối async cho SQLAlchemy |
| `JWT_SECRET` | `9f86d081...` | Khóa ký JWT & HMAC `guest_token` *(cần thay bằng chuỗi ngẫu nhiên mạnh trên production)* |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `720` | Thời hạn JWT (12 giờ) |
| `TICK_INTERVAL_SECONDS` | `5` | Chu kỳ chạy background `ticker` (giây) |
| `CORS_ORIGINS` | `http://localhost:5173` | Origin được phép gọi CORS |
| `ADMIN_USERNAME` | `admin` | Tên đăng nhập tài khoản Admin seed mặc định |
| `ADMIN_PASSWORD` | `123456` | Mật khẩu Admin seed mặc định *(cần đổi ngay sau khi triển khai)* |

---

## 4. Quy trình triển khai bằng Docker Compose

### Bước 1: Build và khởi động stack

```bash
docker compose up --build -d
```

### Bước 2: Kiểm tra trạng thái container

```bash
docker compose ps
```

Tất cả 3 service (`db`, `backend`, `frontend`) phải ở trạng thái `Up`, riêng `db` phải đạt `Up (healthy)`.

### Bước 3: Kiểm tra khởi tạo dữ liệu (`seed.py`)

Khi `backend` khởi động lần đầu:
1. Retry kết nối PostgreSQL tối đa `10` lần (mỗi lần cách `2` giây).
2. Tự động tạo 6 bảng qua SQLAlchemy `create_all`.
3. Chạy seed idempotent: tạo tài khoản Admin (`ADMIN_USERNAME` / `ADMIN_PASSWORD`, số dư `5.000.000 ₫`) và **14 trạm sạc mẫu** tại Hà Nội.

Xem log khởi động để xác nhận:

```bash
docker compose logs -f backend
```

---

## 5. Vận hành, Backup & Khôi phục dữ liệu

### 5.1 Dừng / Khởi động lại hệ thống

```bash
# Dừng container nhưng giữ nguyên dữ liệu PostgreSQL (volume db_data)
docker compose down

# Dừng và XÓA SẠCH dữ liệu để seed lại từ đầu
docker compose down -v
```

### 5.2 Sao lưu & Khôi phục PostgreSQL (`pg_dump` / `psql`)

```bash
# Backup database ra file SQL
docker compose exec -T db pg_dump -U postgres csms > backup_csms.sql

# Restore từ file backup
Get-Content backup_csms.sql | docker compose exec -T db psql -U postgres -d csms
```

---

## 6. Triển khai chế độ phát triển cục bộ (Local Dev)

Khi cần debug trực tiếp Backend/Frontend không qua container:
1. Chạy riêng container `db` hoặc PostgreSQL cục bộ, cập nhật `DATABASE_URL` trỏ về `localhost`.
2. Backend (`backend/`):
   ```bash
   python -m venv .venv
   pip install -r requirements.txt
   fastapi dev app/main.py --port 8001
   ```
3. Frontend (`frontend/app/`):
   ```bash
   npm install
   npm run dev
   ```
   *(Vite mặc định proxy `/api` tới `http://localhost:8001` theo `frontend/app/vite.config.ts`).*

---

## 7. Checklist kiểm tra sau triển khai (Post-Deploy Verification)

### 7.1 Môi trường PUBLIC — <https://csms.anhduclee.io.vn> ✅ đã kiểm chứng

| STT | Hạng mục kiểm tra | URL | Kết quả thực tế |
| :---: | --- | --- | --- |
| 1 | Health check Backend | <https://csms.anhduclee.io.vn/api/health> | ✅ `200 OK` — `{"status":"ok"}` |
| 2 | Reverse proxy `/api/` → Backend | <https://csms.anhduclee.io.vn/api/stations> | ✅ `200 OK` — JSON 14 trạm / 38 trụ |
| 3 | Giao diện bản đồ Leaflet | <https://csms.anhduclee.io.vn> | ✅ Trang “CSMS – Quản lý trạm sạc xe điện”, 14 marker |
| 4 | Đăng nhập Admin | <https://csms.anhduclee.io.vn/login> | Đăng nhập bằng tài khoản admin → `/admin` hiện thống kê |
| 5 | Đăng ký User & nạp ví | <https://csms.anhduclee.io.vn/register> → `/profile` | Tạo tài khoản mới và nạp tiền VND thành công |
| 6 | HTTPS | Bất kỳ URL nào ở trên | ✅ Chứng chỉ hợp lệ, không cảnh báo trình duyệt |

```bash
# Kiểm tra nhanh toàn bộ bằng terminal
curl -fsS https://csms.anhduclee.io.vn/api/health          # {"status":"ok"}
curl -fsS https://csms.anhduclee.io.vn/api/stations | head -c 200
```

### 7.2 Môi trường LOCAL (Docker Compose)

| STT | Hạng mục kiểm tra | Lệnh / URL | Kết quả kỳ vọng |
| :---: | --- | --- | --- |
| 1 | Health check Backend | `curl http://localhost:8000/api/health` | `200 OK` — `{"status":"ok"}` |
| 2 | Reverse proxy Nginx → Backend | `curl http://localhost:5173/api/health` | `200 OK` — `{"status":"ok"}` |
| 3 | Dữ liệu trạm sạc seed | `curl http://localhost:8000/api/stations` | Trả về JSON danh sách 14 trạm sạc |
| 4 | Giao diện bản đồ Leaflet | Mở `http://localhost:5173` | Hiển thị bản đồ với 14 marker trạm sạc |
| 5 | Tài liệu Swagger OpenAPI | Mở `http://localhost:8000/docs` | Hiển thị đầy đủ 30 endpoint |
| 6 | Đăng nhập Admin | Đăng nhập tại `/login` với tài khoản trong `.env` | Truy cập được `/admin` và xem thống kê |

> Xem thêm hướng dẫn build chi tiết tại [`docs/build.md`](./build.md) và thông tin tài khoản demo tại [`docs/demo-and-accounts.md`](./demo-and-accounts.md).
