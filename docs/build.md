# Build Guide — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện — Giả lập)

> Hướng dẫn **build, kiểm tra và chạy** hệ thống CSMS. Tài liệu phục vụ cả ba đối tượng: lập trình viên mới clone repo, người cài đặt demo, và CI/CD.

---

## 1. Yêu cầu môi trường

### 1.1 Bản tối thiểu đã kiểm chứng

| Công cụ | Phiên bản đã kiểm chứng | Dùng để | Bắt buộc? |
| --- | --- | --- | --- |
| **Docker Desktop** | `29.10.1` | Build & chạy toàn bộ stack | ✅ Bắt buộc cho luồng Docker |
| **Docker Compose** | `v5.8.1` | Điều phối 3 service | ✅ |
| **Python** | `3.12.14` | Kiểm tra backend (compileall + OpenAPI) | ⬜ Chỉ khi kiểm tra backend cục bộ |
| **Node.js** | `24.21.0` | Typecheck + build frontend | ⬜ Chỉ khi kiểm tra frontend cục bộ |
| **GNU Make** | bất kỳ | Chạy `make <target>` | ⬜ Tùy chọn (trên Windows dùng `.ps1`) |
| **PowerShell** | `5.1` hoặc `7+` | Chạy `scripts/build.ps1` | ✅ Trên Windows |

> 💡 **Không cần cài Python/Node trên máy** nếu bạn chỉ muốn chạy ứng dụng: Docker image đã đóng gói sẵn mọi thứ. Python/Node chỉ cần khi bạn muốn chạy kiểm tra cục bộ.

### 1.2 Cổng mạng cần trống

| Cổng | Service | Ghi chú |
| --- | --- | --- |
| `5173` | Frontend (Nginx) | Giao diện web |
| `8000` | Backend (FastAPI) | API + Swagger UI |

> Cổng `5432` của PostgreSQL **không** map ra host — chỉ truy cập được trong Docker network.

---

## 2. Luồng 1 — Build & chạy bằng Docker Compose (khuyên dùng)

Đây là luồng **duy nhất** cần thiết để dựng hệ thống hoàn chỉnh.

```bash
# 1. Tạo file cấu hình môi trường
cp .env.example .env          # Linux/macOS
# Copy-Item .env.example .env  # Windows PowerShell

# 2. Build image và khởi động 3 service
docker compose build
docker compose up -d

# 3. Kiểm tra trạng thái
docker compose ps
```

**Kết quả mong đợi:**

```text
NAME              IMAGE          STATUS
csms-backend-1    csms-backend   Up
csms-db-1         postgres:18    Up (healthy)
csms-frontend-1   csms-frontend  Up
```

**Truy cập:**

| Dịch vụ | URL (cục bộ) | URL (public — đã triển khai) |
| --- | --- | --- |
| Giao diện web | http://localhost:5173 | <https://csms.anhduclee.io.vn> |
| Swagger UI | http://localhost:8000/docs | <https://csms.anhduclee.io.vn/docs> |
| Health check | http://localhost:8000/api/health | <https://csms.anhduclee.io.vn/api/health> |

**Kiểm tra nhanh sau khi chạy:**

```bash
curl http://localhost:8000/api/health
# {"status":"ok"}

curl http://localhost:8000/api/stations | head -c 200
# Danh sách 14 trạm sạc Hà Nội
```

**Kiểm tra bản public (không cần Docker):**

```bash
curl -fsS https://csms.anhduclee.io.vn/api/health
# {"status":"ok"}
```

**Dọn dẹp:**

```bash
docker compose down          # dừng, giữ dữ liệu
docker compose down -v       # dừng + xoá volume (seed lại từ đầu)
```

---

## 3. Luồng 2 — Build & kiểm tra cục bộ (không qua Docker)

Dùng khi bạn sửa code và muốn kiểm tra nhanh mà chưa cần dựng cả stack.

### 3.1 Windows — dùng `scripts/build.ps1` (khuyên dùng)

Script chỉ cần **Windows PowerShell 5.1** trở lên, **không cần** `make`, `python` hay `node` có sẵn trong `PATH` (script tự dò, kể cả runtime của DSH).

```powershell
# Chạy toàn bộ kiểm tra cục bộ (backend + frontend)
.\scripts\build.ps1

# Chỉ kiểm tra backend
.\scripts\build.ps1 backend

# Chỉ kiểm tra frontend
.\scripts\build.ps1 frontend

# Build & chạy Docker (+ chờ /api/health)
.\scripts\build.ps1 docker

# Chạy tất cả: backend + frontend + docker
.\scripts\build.ps1 verify

# Chỉ định đường dẫn công cụ thủ công
.\scripts\build.ps1 backend -PythonExe "C:\Python312\python.exe"
```

> ⚠️ Nếu bị chặn bởi Execution Policy, chạy: `powershell -ExecutionPolicy Bypass -File .\scripts\build.ps1`

**Script làm gì ở từng tác vụ:**

| Tác vụ | Các bước thực hiện |
| --- | --- |
| `backend` | Tạo `.venv` → `pip install -r backend/requirements.txt` → `python -m compileall backend/app` → import `app.main` và in số path/operation OpenAPI |
| `frontend` | `pnpm install` (nếu chưa có `node_modules`) → `tsc -b` → `vite build` |
| `docker` | Tạo `.env` nếu thiếu → `docker compose build` → `up -d` → chờ `/api/health` (tối đa 60 giây) |
| `verify` | `backend` + `frontend` + `docker` |
| `clean` | Xoá `dist`, `node_modules`, `.venv`, `__pycache__` và `docker compose down -v` |

**Kết quả mẫu:**

```text
================================================================
 CSMS — Build & Verify
 Repo: C:\Users\duc\Documents\CNPM\csms
================================================================

==> BACKEND — cài dependencies & kiểm tra
    [OK]   Python: ...\.venv\Scripts\python.exe (Python 3.12.14)
    [OK]   virtualenv: ...\.venv
    [OK]   pip install -r backend/requirements.txt
    [OK]   python -m compileall backend/app (cú pháp hợp lệ)
    [OK]   Import app.main + OpenAPI OK (OPENAPI_PATHS=26, OPENAPI_OPS=30)

================================================================
 KẾT QUẢ: TẤT CẢ ĐỀU PASS
================================================================
```

### 3.2 Linux / macOS — dùng `Makefile`

```bash
make help        # xem danh sách lệnh
make backend     # cài deps + compileall + OpenAPI
make frontend    # npm ci + tsc -b + vite build
make docker      # build & khởi động stack + chờ health
make verify      # toàn bộ
make clean       # dọn artefact & volume
```

> Trên Windows nếu có **Git Bash** + **GNU Make** (`choco install make`) thì `make` cũng dùng được.

### 3.3 Chạy thủ công từng bước

**Backend:**

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
fastapi dev app/main.py --port 8001
```

> 🔧 **Lưu ý quan trọng:** `frontend/app/vite.config.ts` proxy `/api` tới **`http://localhost:8001`**. Nếu chạy backend ở cổng `8000` hoặc `8001` khác mặc định, phải sửa `server.proxy['/api'].target` cho khớp.

**Frontend:**

```bash
cd frontend/app
npm install
npm run dev      # Vite dev server
npm run build    # tsc -b && vite build  (kiểm tra đầy đủ)
npm run lint     # oxlint
```

---

## 4. Luồng 3 — CI/CD

Pipeline tối thiểu nên chạy trong môi trường CI:

```yaml
# Pseudo-YAML minh hoạ các bước
steps:
  - name: Backend syntax + import
    run: |
      python -m compileall -q backend/app
      cd backend && python -c "from app.main import app; app.openapi()"

  - name: Frontend typecheck + build
    run: |
      cd frontend/app
      npm ci
      npm run build

  - name: Smoke test (Docker)
    run: |
      cp .env.example .env
      docker compose build
      docker compose up -d
      for i in $(seq 1 30); do
        curl -fsS http://localhost:8000/api/health && break
        sleep 2
      done
      curl -fsS http://localhost:8000/api/stations
```

---

## 5. Thành phần image Docker

### 5.1 Backend (`backend/Dockerfile`)

```dockerfile
FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
EXPOSE 8000
CMD ["fastapi", "run", "app/main.py"]
```

### 5.2 Frontend (`frontend/Dockerfile`) — multi-stage

| Stage | Base | Việc làm |
| --- | --- | --- |
| `build` | `node:22-alpine` | `npm ci` → `npm run build` → sinh ra `dist/` |
| final | `nginx:alpine` | Copy `dist/` vào Nginx + `nginx.conf` (proxy `/api/` và SPA fallback) |

> **Tách build khỏi runtime:** image cuối cùng chỉ chứa static files + Nginx, **không** chứa Node.js hay `node_modules` → nhỏ và an toàn hơn.

### 5.3 Biến môi trường (`compose.yaml` → `env_file: .env`)

Các biến được cả `db` và `backend` đọc. Xem đầy đủ trong [`README.md`](../README.md#cấu-hình-biến-môi-trường) hoặc [`.env.example`](../.env.example).

---

## 6. Checklist trước khi nộp / merge

- [ ] `docker compose build` thành công, không lỗi.
- [ ] `docker compose up -d` → cả 3 container `Up`, `db` ở trạng thái `healthy`.
- [ ] `GET /api/health` trả `{"status":"ok"}`.
- [ ] `GET /api/stations` trả 14 trạm.
- [ ] Mở http://localhost:5173 thấy bản đồ Leaflet hiển thị marker.
- [ ] Đăng nhập `admin` / `123456` thấy giao diện quản trị.
- [ ] `tsc -b` và `vite build` không lỗi.
- [ ] `python -m compileall backend/app` không lỗi.
- [ ] Số path OpenAPI = **26** (`OPENAPI_PATHS=26`).
- [ ] `git status` sạch — không commit `.env`, `node_modules`, `.venv`, `dist`.

---

## 7. Lỗi thường gặp & cách xử lý

| Triệu chứng | Nguyên nhân | Cách xử lý |
| --- | --- | --- |
| `Error: port is already allocated` | Cổng `5173` hoặc `8000` đang bị chiếm | Dừng process đang dùng, hoặc sửa mapping trong `compose.yaml` |
| `backend` khởi động rồi thoát, log báo kết nối DB thất bại | Container `db` chưa healthy, hoặc `.env` thiếu/ sai `DATABASE_URL` | Kiểm tra `docker compose ps`; xác nhận `db` là `healthy`; so `.env` với `.env.example` |
| Frontend gọi API bị lỗi 404/502 | Chạy `vite dev` mà backend ở cổng khác `8001` (hoặc ngược lại) | Sửa `server.proxy['/api'].target` trong `frontend/app/vite.config.ts` |
| `python` chỉ mở Microsoft Store | Windows chỉ có shim, chưa cài Python thật | Cài Python từ python.org, hoặc dùng `scripts/build.ps1` (tự dò runtime khác) |
| `scripts\build.ps1` báo lỗi cú pháp ở ký tự tiếng Việt | File `.ps1` bị lưu thành ANSI thay vì UTF-8 có BOM | Lưu lại file dạng **UTF-8 with BOM** (PowerShell 5.1 cần BOM để đọc tiếng Việt đúng) |
| `ModuleNotFoundError: No module named 'app'` khi tự chạy script Python | Chạy từ thư mục khác, `sys.path` không có `backend/` | `cd backend` rồi chạy, hoặc dùng `scripts/build.ps1 backend` |
| `npm ci` lỗi `package-lock.json` không khớp | `package.json` đã đổi nhưng lockfile chưa cập nhật | `npm install` để cập nhật lockfile rồi commit |
| Đăng nhập `admin` bị từ chối | `.env` đổi `ADMIN_USERNAME` / `ADMIN_PASSWORD`, nhưng DB đã seed tài khoản cũ | `docker compose down -v` để reset dữ liệu rồi `up -d` lại |
| Dữ liệu test rác còn lại | Volume `db_data` giữ trạng thái cũ | `docker compose down -v` |

---

## 8. Kết quả build đã kiểm chứng

Các số liệu dưới đây thu được từ lần chạy thật trên máy phát triển:

| Hạng mục | Kết quả |
| --- | --- |
| `docker compose build` | ✅ Build thành công `csms-backend` và `csms-frontend` |
| `docker compose up -d` | ✅ `db` healthy, `backend` :8000, `frontend` :5173 |
| `GET /api/health` | ✅ `{"status":"ok"}` |
| `GET /api/stations` | ✅ 14 trạm |
| Đăng nhập admin | ✅ `is_admin=true`, số dư 5.000.000 ₫ |
| `tsc -b` | ✅ PASS |
| `vite build` | ✅ PASS (81 modules, ~468 kB) |
| `python -m compileall backend/app` | ✅ PASS |
| OpenAPI | ✅ **26 path / 30 operation** |
| `make help` / `make -n backend` (trong container Alpine) | ✅ PASS |
