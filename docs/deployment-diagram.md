# Deployment Diagram — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện — Giả lập)

Tài liệu này đặc tả chi tiết **Deployment Diagram** (Dòng 13 checklist bàn giao, thuộc nhóm UML Diagrams), phản ánh đúng cấu trúc triển khai thực tế của hệ thống CSMS qua Docker Compose ([`compose.yaml`](../compose.yaml)), hai `Dockerfile`, cấu hình Nginx ([`frontend/nginx.conf`](../frontend/nginx.conf)) và chế độ phát triển cục bộ ([`frontend/app/vite.config.ts`](../frontend/app/vite.config.ts)).

> Xem thêm bức tranh tổng hợp 6 loại sơ đồ tại [`docs/uml-diagrams.md`](./uml-diagrams.md) và sơ đồ thành phần chi tiết tại [`docs/component-diagram.md`](./component-diagram.md).

---

## 1. Sơ đồ triển khai Runtime — Docker Compose (`DD-01`)

Hệ thống chạy 3 container (`frontend`, `backend`, `db`) trong cùng một bridge network mặc định của Docker Compose (`csms_default`), kết nối trực tiếp tới trình duyệt người dùng trên máy host.

> **Trạng thái triển khai:** hệ thống đã được **triển khai công khai** tại
> **<https://csms.anhduclee.io.vn>** (HTTPS). Trên môi trường public, một reverse proxy có TLS phía
> trước ánh xạ domain tới container `frontend`; Nginx trong container tiếp tục proxy `/api/*` sang
> `backend:8000` như sơ đồ dưới đây.

```mermaid
flowchart TB
    Browser["🖥️ Trình duyệt người dùng<br/>(User / Guest / Admin)"]
    PublicBrowser["🌍 Trình duyệt qua Internet<br/>https://csms.anhduclee.io.vn"]
    DevClient["🛠️ Dev / QA Client<br/>(Swagger UI / curl / pytest)"]

    subgraph Edge["🔐 Edge (Public)"]
        TLS["Reverse Proxy + TLS<br/>csms.anhduclee.io.vn:443 → frontend:80"]
    end

    subgraph Host["🖧 Máy Host (Docker Compose — compose.yaml)"]
        subgraph Network["🌐 Docker Bridge Network (csms_default)"]
            subgraph FE["📦 Container: frontend<br/>Base: nginx:alpine (từ node:22-alpine build)"]
                Nginx["Nginx HTTP Server :80<br/>/ → /usr/share/nginx/html (SPA fallback)<br/>/api/* → proxy_pass http://backend:8000"]
            end

            subgraph BE["📦 Container: backend<br/>Base: python:3.12-slim"]
                FastAPI["FastAPI + Uvicorn :8000<br/>CMD: fastapi run app/main.py<br/>Lifespan: create_all() + seed_all() + ticker_loop(5s)"]
            end

            subgraph DB["📦 Container: db<br/>Image: postgres:18-alpine"]
                Postgres[("PostgreSQL 18 :5432<br/>DB: csms (6 bảng)<br/>Healthcheck: pg_isready (5s × 12)")]
                Volume[("💾 Named Volume: db_data<br/>/var/lib/postgresql")]
                Postgres --- Volume
            end
        end
    end

    PublicBrowser -->|"HTTPS :443"| TLS
    TLS -->|"HTTP :80"| Nginx
    Browser -->|"HTTP :5173 → :80 (local)"| Nginx
    DevClient -->|"HTTP :8000 (API & /docs)"| FastAPI
    Nginx -->|"HTTP proxy_pass :8000<br/>(nội bộ Docker)"| FastAPI
    FastAPI -->|"asyncpg TCP :5432<br/>DATABASE_URL (@db:5432/csms)"| Postgres
    BE -.->|"depends_on: service_healthy"| DB
    FE -.->|"depends_on: backend"| BE
```

---

## 2. Sơ đồ triển khai Phát triển cục bộ & Build (`DD-02`)

Ngoài chế độ Docker Compose, hệ thống hỗ trợ chạy trực tiếp trên máy phát triển (không container hóa Backend/Frontend) và quy trình đóng gói multi-stage build.

```mermaid
flowchart LR
    subgraph LocalDev["💻 Chế độ Local Dev (ngoài Docker)"]
        ViteDev["Vite Dev Server :5173<br/>npm run dev<br/>proxy /api → localhost:8001"]
        FastAPIDev["FastAPI Dev :8001<br/>fastapi dev app/main.py --port 8001"]
        LocalPG[("PostgreSQL cục bộ / container db<br/>ví dụ localhost:5433/csms")]
        ViteDev -->|"HTTP /api/*"| FastAPIDev
        FastAPIDev -->|"asyncpg"| LocalPG
    end

    subgraph BuildFE["🏗️ Multi-stage Build Frontend"]
        NodeStage["Stage 1: node:22-alpine<br/>npm ci && npm run build<br/>→ /app/dist"] --> NginxStage["Stage 2: nginx:alpine<br/>COPY nginx.conf + dist/"]
    end
```

---

## 3. Đặc tả Node, Artifact và Cổng kết nối

| Node / Service | Artifact / Image gốc | Cổng nội bộ | Cổng Host | Phụ thuộc khởi động | Restart Policy |
| --- | --- | :---: | :---: | --- | --- |
| **`frontend`** | Build từ [`frontend/Dockerfile`](../frontend/Dockerfile) (`node:22-alpine` → `nginx:alpine`) + [`nginx.conf`](../frontend/nginx.conf) | `80` | `5173` | `backend` | `unless-stopped` |
| **`backend`** | Build từ [`backend/Dockerfile`](../backend/Dockerfile) (`python:3.12-slim` + `requirements.txt` + `app/`) | `8000` | `8000` | `db` (`condition: service_healthy`) | `unless-stopped` |
| **`db`** | `postgres:18-alpine` + volume `db_data` (`/var/lib/postgresql`) | `5432` | *(không publish)* | — | `unless-stopped` |

### Trình tự khởi động (Startup Sequence)
1. Docker khởi động **`db`** và kiểm tra `pg_isready -U ${POSTGRES_USER:-csms} -d ${POSTGRES_DB:-csms}` mỗi `5s` (tối đa `12` lần, timeout `5s`).
2. Khi `db` đạt `healthy`, Docker khởi động **`backend`**. Hàm `_init_database()` trong [`backend/app/main.py`](../backend/app/main.py) thử kết nối tối đa `10` lần (nghỉ `2s`/lần), chạy `create_all()` tạo 6 bảng, chạy `seed_all()` idempotent và khởi chạy `ticker_loop` định kỳ `TICK_INTERVAL_SECONDS` (`5s`).
3. **`frontend`** khởi chạy Nginx phục vụ static bundle `/usr/share/nginx/html` (SPA fallback `try_files $uri $uri/ /index.html`) và chuyển tiếp `/api/` sang `http://backend:8000`.

---

## 4. Lưu trữ bền vững & Ranh giới bảo mật

| Thành phần | Vị trí / Cấu hình | Ý nghĩa triển khai |
| --- | --- | --- |
| **PostgreSQL Data** | Named volume `db_data` mount tại `/var/lib/postgresql` | Giữ toàn bộ dữ liệu tài khoản, trạm, đặt trước, phiên sạc và thanh toán khi restart container (`docker compose down -v` mới xóa). |
| **Cô lập Database** | Không khai báo `ports:` cho service `db` trong `compose.yaml` | PostgreSQL chỉ chấp nhận kết nối từ trong mạng Docker nội bộ (`db:5432`), không lộ ra ngoài host. |
| **Truyền thông tin cấu hình** | `.env` (tạo từ [`.env.example`](../.env.example)) nạp qua `env_file` cho `db` và `backend` | Tách `POSTGRES_PASSWORD`, `JWT_SECRET`, `ADMIN_PASSWORD` khỏi image build. |
| **Reverse Proxy & CORS** | Nginx proxy `/api/` cùng origin `:5173`; `CORS_ORIGINS` cấu hình trong `.env` | Trình duyệt gọi `/api/*` qua cùng origin `http://localhost:5173`, giảm lỗi CORS và che giấu cổng nội bộ backend khi chạy production/demo. |
