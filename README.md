# CSMS — Hệ thống Quản lý Trạm Sạc Xe Điện (Giả lập)

Ứng dụng web mô phỏng hệ thống quản lý trạm sạc xe điện (Charging Station Management System) hoạt động theo thời gian thực. Toàn bộ giao dịch và chi phí sử dụng đơn vị **VND**, tính trực tiếp theo thời lượng sạc nhân đơn giá theo giờ (`price_per_hour`), không sử dụng thông số phần cứng hay điện năng `kWh`.

---

## Tính năng chính

- **Bản đồ trạm sạc trực quan (Màn hình mặc định):**
  - Hiển thị danh sách trạm sạc trên bản đồ Leaflet (OpenStreetMap) theo tọa độ (`lat`, `lon`).
  - Tìm kiếm địa chỉ tiếng Việt (hỗ trợ bỏ dấu, không phân biệt hoa/thường), focus bản đồ và xem chi tiết từng trụ (`available`, `charging`, `offline`), đơn giá/giờ và lịch đặt chỗ.
- **Tài khoản & Ví giả lập (User):**
  - Đăng ký, đăng nhập (JWT Bearer Token, hash mật khẩu bằng Argon2), đổi mật khẩu.
  - Nạp tiền vào ví giả lập (VND) và theo dõi lịch sử đặt trước, phiên sạc, thanh toán tại trang **Tài khoản**.
- **Đặt trước khung giờ & Chính sách hoàn cọc:**
  - Đặt trước tối thiểu `15 phút`, tối đa `24 giờ` và phải đặt trước ít nhất `1 giờ` so với thời điểm hiện tại.
  - Tự động tính và trừ tiền cọc (`deposit_amount`) ngay khi đặt.
  - Hủy lịch trước `start_time >= 1 giờ`: hoàn **100%** cọc; hủy trước `< 1 giờ`: hoàn **50%** cọc; quá `end_time` không đến sạc (no-show): mất **100%** cọc.
- **Phiên sạc thời gian thực (User & Khách vãng lai):**
  - **User đã đăng nhập:** Sạc theo lịch đặt trước hoặc sạc vãng lai (yêu cầu số dư tối thiểu đủ cho 1 giờ sạc nếu không có lịch đặt). Hỗ trợ kết thúc sớm (hoàn phần cọc dư) hoặc sạc quá giờ đặt (trừ thêm phần vượt cọc).
  - **Khách vãng lai (`user_id = NULL`):** Không cần đăng nhập; hệ thống cấp `guest_token` (HMAC-SHA256 stateless) gửi qua header `X-Guest-Token` để chủ động dừng phiên và thanh toán sau khi kết thúc. Tự động chặn nếu trụ còn `< 15 phút` tới lượt đặt trước kế tiếp.
- **Tác vụ nền thời gian thực (`ticker`):**
  - Chạy định kỳ mỗi `5 giây` (`TICK_INTERVAL_SECONDS`): tự động ngắt phiên khi chạm `start_time` của lượt đặt kế tiếp của người khác, ngắt phiên vượt quá thời lượng tối đa `2 giờ`, thu cọc lịch no-show và đồng bộ trạng thái trụ.
- **Trang Quản trị (Admin):**
  - Thống kê tổng quan: số trạm, trạng thái trụ, phiên đang sạc, lịch đặt đang giữ, tổng doanh thu và tổng tiền hoàn.
  - Thêm/sửa/xóa trạm sạc và trụ sạc (chặn xóa nếu đã phát sinh lịch sử phiên/đặt chỗ).
  - Chuyển trụ sang `offline` trong **1 transaction duy nhất**: tự động ngắt phiên đang chạy (hoàn 100% tiền/cọc cho User, miễn phí cho khách vãng lai), hoàn 100% cọc cho tất cả lịch `booked` bị ảnh hưởng và khóa đặt mới cho đến khi mở lại `available`.
  - Xem lịch sử toàn bộ phiên sạc, đặt trước và thanh toán.

---

## Công nghệ sử dụng

| Thành phần | Công nghệ |
| --- | --- |
| **Database** | PostgreSQL (`postgres:18-alpine`), `TIMESTAMPTZ` (UTC), khóa bi quan `SELECT ... FOR UPDATE` |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy (asyncio), `asyncpg`, Pydantic v2, `pwdlib[argon2]`, `python-jose` |
| **Frontend** | React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router v7, Leaflet & `react-leaflet` |
| **Triển khai** | Docker Compose (`compose.yaml`), Nginx (reverse proxy `/api/` tới Backend) |

---

## Cấu trúc thư mục

```text
.
├── AGENTS.md                        # Đặc tả kiến trúc, database và quy tắc nghiệp vụ
├── compose.yaml                     # Cấu hình chạy db, backend, frontend với Docker Compose
├── .env.example                     # Mẫu biến môi trường
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── core/
│       │   └── config.py            # Đọc biến môi trường & cấu hình nghiệp vụ (Singleton)
│       ├── db/
│       │   ├── session.py           # Base, AsyncEngine, AsyncSessionLocal, get_db, create_all
│       │   ├── transaction.py       # transaction(db) — commit/rollback thay @Transactional
│       │   └── queries/             # Hàm truy vấn theo bảng: users, stations, chargers,
│       │                            #   reservations, sessions, payments
│       ├── deps.py                  # Dependency xác thực JWT / khách vãng lai / admin
│       ├── main.py                  # Khởi tạo FastAPI, lifespan (create_all, seed, ticker)
│       ├── security.py              # Hash mật khẩu Argon2, JWT, HMAC guest token
│       ├── seed.py                  # Seed tài khoản admin và 14 trạm sạc mẫu tại Hà Nội
│       ├── models/                  # 6 bảng: User, Station, Charger, Reservation, ChargingSession, Payment
│       ├── schemas/                 # Pydantic request/response schemas
│       ├── routers/                 # auth, wallet, stations, reservations, sessions, admin
│       └── services/                # Logic nghiệp vụ, tính tiền, refund strategy, ticker chạy nền
└── frontend/
    └── app/
        ├── Dockerfile               # Build Vite + phục vụ bằng Nginx
        ├── nginx.conf               # Proxy /api/ -> http://backend:8000 & SPA fallback
        ├── package.json
        ├── vite.config.ts
        └── src/
            ├── api/                 # Fetch client & TypeScript types
            ├── components/          # StationMap, ChargerCard, ReservationDialog, TopUpDialog, Navbar...
            ├── context/             # AuthContext
            ├── hooks/               # usePolling
            ├── lib/                 # Định dạng tiền/thời gian & lưu phiên đang chạy
            └── pages/               # MapPage, LoginPage, RegisterPage, ProfilePage, AdminPage
```

---

## 🌐 Bản demo trực tuyến (đã triển khai)

**Link demo chính thức: <https://csms.anhduclee.io.vn>**

| Thành phần | Địa chỉ |
| --- | --- |
| Giao diện web | <https://csms.anhduclee.io.vn> |
| Swagger UI / OpenAPI | <https://csms.anhduclee.io.vn/docs> |
| Health check | <https://csms.anhduclee.io.vn/api/health> → `{"status":"ok"}` |
| Tài khoản admin mặc định | `admin` / `123456` (xem [`.env.example`](.env.example)) |

Hệ thống đã được triển khai công khai với HTTPS; Frontend và Backend phục vụ cùng một origin qua
Nginx reverse proxy `/api/`. Thông tin tài khoản và dữ liệu mẫu xem tại
[`docs/demo-and-accounts.md`](docs/demo-and-accounts.md).

---

## Cài đặt & Chạy bằng Docker Compose (chạy cục bộ)

### Yêu cầu
- Docker & Docker Compose v2

### Các bước thực hiện

1. **Tạo file `.env` từ file mẫu:**

   Trên Windows PowerShell:
   ```powershell
   Copy-Item .env.example .env
   ```

   Trên Linux / macOS:
   ```bash
   cp .env.example .env
   ```

2. **Build và khởi động toàn bộ dịch vụ (`db`, `backend`, `frontend`):**

   ```bash
   docker compose up --build -d
   ```

3. **Truy cập ứng dụng:**
   - **Giao diện web (Frontend):** http://localhost:5173
   - **Backend API & Swagger UI:** http://localhost:8000/docs
   - **Health Check:** http://localhost:8000/api/health

   > 💡 Nếu chỉ muốn dùng thử nhanh mà không cài đặt gì, dùng luôn bản public:
   > **<https://csms.anhduclee.io.vn>**

4. **Xem log hoặc dừng hệ thống:**
   ```bash
   docker compose logs -f backend
   docker compose down
   ```
   > Thêm `-v` (`docker compose down -v`) nếu muốn xóa luôn dữ liệu volume PostgreSQL để seed lại từ đầu.

### Dữ liệu khởi tạo mặc định (`seed.py`)

Khi backend khởi động lần đầu, hệ thống tự tạo bảng và seed idempotent:
- **Tài khoản Admin:** lấy theo `ADMIN_USERNAME` và `ADMIN_PASSWORD` trong `.env` (theo `.env.example` mặc định là `admin` / `123456`, số dư mẫu `5.000.000 ₫`).
- **Tài khoản User thường:** tự đăng ký tài khoản mới tại trang `/register` (hoặc `POST /api/auth/register`) rồi nạp tiền ví giả lập để sử dụng.
- **Trạm & Trụ sạc mẫu:** **14 trạm sạc** tại Hà Nội (Hồ Tây, Keangnam, Times City, Royal City, Lotte Center, Vincom Bà Triệu, Aeon Mall Long Biên, Aeon Mall Hà Đông, Cầu Giấy, Mỹ Đình, Đống Đa, Hoàn Kiếm, Linh Đàm, Ocean Park) với các trụ ở trạng thái `available`.

---

## Chạy phát triển cục bộ (Không qua Docker cho Backend/Frontend)

1. **Khởi động PostgreSQL** (có thể dùng riêng container `db` trong `compose.yaml` hoặc PostgreSQL cài sẵn trên máy), sau đó cập nhật `DATABASE_URL` trong `.env` trỏ về `localhost` và đúng port PostgreSQL.

2. **Chạy Backend:**
   ```bash
   cd backend
   python -m venv .venv
   # Windows PowerShell: .venv\Scripts\Activate.ps1
   # Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   fastapi dev app/main.py --port 8001
   ```
   > Lưu ý: `frontend/app/vite.config.ts` mặc định proxy `/api` tới `http://localhost:8001`. Nếu chạy backend ở cổng `8000`, hãy sửa `server.proxy['/api'].target` trong `vite.config.ts` cho khớp.

3. **Chạy Frontend:**
   ```bash
   cd frontend/app
   npm install
   npm run dev
   ```

   Các script hỗ trợ khác của Frontend:
   ```bash
   npm run build   # Kiểm tra TypeScript (tsc -b) và build production
   npm run lint    # Kiểm tra lint bằng oxlint
   ```

---

## Build & kiểm tra nhanh

Hướng dẫn chi tiết (yêu cầu môi trường, luồng CI, xử lý lỗi) xem tại **[`docs/build.md`](docs/build.md)**.

### Windows — PowerShell (không cần `make`)

```powershell
.\scripts\build.ps1            # backend + frontend
.\scripts\build.ps1 backend    # compileall + import OpenAPI
.\scripts\build.ps1 frontend   # tsc -b + vite build
.\scripts\build.ps1 docker     # build & khởi động stack, chờ /api/health
.\scripts\build.ps1 verify     # tất cả các bước trên
```

> Nếu bị chặn Execution Policy: `powershell -ExecutionPolicy Bypass -File .\scripts\build.ps1`

### Linux/macOS — Make

```bash
make help        # danh sách lệnh
make backend     # cài deps + compileall + OpenAPI
make frontend    # npm ci + tsc -b + vite build
make docker      # build & khởi động stack + chờ health
make verify      # toàn bộ
make clean       # dọn artefact build & volume docker
```

### Tài liệu kỹ thuật khác

| Tài liệu | Nội dung |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | Đặc tả kiến trúc, database, 9 Use Case và 8 Edge Case |
| [`docs/sprint-backlogs.md`](docs/sprint-backlogs.md) | Sprint Backlog 1 & 2, ma trận truy vết UC/EB |
| [`docs/component-diagram.md`](docs/component-diagram.md) | Component / Deployment / Sequence Diagram |
| [`docs/test-scenario.md`](docs/test-scenario.md) | 3 kịch bản kiểm thử End-to-End |
| [`docs/design-pattern-singleton.md`](docs/design-pattern-singleton.md) | Design pattern Singleton và cách áp dụng trong CSMS |
| [`docs/design-patterns-fastapi.md`](docs/design-patterns-fastapi.md) | **Ghi chú Spring Boot → FastAPI:** vì sao không dùng Repository/Observer kiểu Spring, bảng ánh xạ khái niệm |
| [`docs/contributions.md`](docs/contributions.md) | Thành viên, vai trò (Lê Anh Đức — Trưởng nhóm kiêm DevOps), phân công đầu việc và đóng góp theo commit |
| [`docs/build.md`](docs/build.md) | Hướng dẫn build & kiểm tra chi tiết |

---

## Cấu hình biến môi trường

| Biến | Mặc định (`.env.example` / `config.py`) | Mô tả |
| --- | --- | --- |
| `POSTGRES_DB` | `csms` | Tên database PostgreSQL |
| `POSTGRES_USER` | `postgres` | Tên người dùng PostgreSQL |
| `POSTGRES_PASSWORD` | `secret` | Mật khẩu PostgreSQL |
| `DATABASE_URL` | `postgresql+asyncpg://postgres:secret@db:5432/csms` | Chuỗi kết nối asyncpg của SQLAlchemy |
| `JWT_SECRET` | *(trong `.env.example`)* | Khóa bí mật ký JWT và HMAC `guest_token` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `720` | Thời hạn JWT access token (phút) |
| `TICK_INTERVAL_SECONDS` | `5` | Chu kỳ chạy tác vụ nền `ticker` (giây) |
| `CORS_ORIGINS` | `http://localhost:5173` | Danh sách origin được phép gọi API (phân tách bằng dấu `,`) |
| `ADMIN_USERNAME` | `admin` | Tên đăng nhập tài khoản quản trị seed tự động |
| `ADMIN_PASSWORD` | `123456` | Mật khẩu tài khoản quản trị seed tự động |
| `MIN_RESERVATION_MINUTES` | `15` | Thời lượng đặt trước tối thiểu (phút) |
| `MAX_RESERVATION_HOURS` | `24` | Thời lượng đặt trước tối đa (giờ) |
| `GUEST_BLOCK_MINUTES` | `15` | Ngưỡng chặn khách vãng lai trước giờ đặt tiếp theo (phút) |

---

## Cấu trúc Database & Quy tắc tính phí

### 6 bảng chính (`backend/app/models/`)
- `users`: tài khoản (`id`, `username`, `password_hash`, `is_admin`, `balance`).
- `stations`: trạm sạc (`id`, `address`, `lat`, `lon`, `price_per_hour`).
- `chargers`: trụ sạc thuộc trạm (`id`, `station_id`, `code`, `status`: `'available' | 'charging' | 'offline'`).
- `reservations`: đặt chỗ (`id`, `user_id`, `charger_id`, `start_time`, `end_time`, `deposit_amount`, `refund_amount`, `status`: `'booked' | 'closed'`).
- `sessions`: phiên sạc (`id`, `user_id` nullable cho khách vãng lai, `charger_id`, `start_time`, `end_time`, `total_amount`, `status`: `'charging' | 'completed'`).
- `payment`: bản ghi thanh toán gắn `1-1` với phiên sạc (`id`, `session_id`, `user_id`, `amount`, `paid_at`).

### Công thức tính tiền
- **Thời lượng (giờ):** `(end_time - start_time).total_seconds() / 3600`
- **Chi phí (VND):** `ROUND(hours * station.price_per_hour, 2)`

---

## Danh sách API Endpoints

Tài liệu tương tác đầy đủ có sẵn tại **<https://csms.anhduclee.io.vn/docs>** (bản public) hoặc `http://localhost:8000/docs` khi chạy backend cục bộ.

| Nhóm | Method & Path | Mô tả |
| --- | --- | --- |
| **Health** | `GET /api/health` | Kiểm tra trạng thái hoạt động của API |
| **Auth** | `POST /api/auth/register` | Đăng ký tài khoản User mới |
| | `POST /api/auth/login` | Đăng nhập và nhận JWT `access_token` |
| | `GET /api/auth/me` | Lấy thông tin tài khoản hiện tại |
| | `POST /api/auth/change-password` | Đổi mật khẩu tài khoản hiện tại |
| **Wallet** | `POST /api/wallet/topup` | Nạp tiền VND vào ví giả lập |
| | `GET /api/wallet/payments` | Lịch sử thanh toán của người dùng |
| **Stations** | `GET /api/stations?q=...` | Danh sách trạm sạc (tìm theo địa chỉ, hỗ trợ tiếng Việt không dấu) |
| | `GET /api/stations/{station_id}` | Chi tiết trạm sạc, danh sách trụ, phiên đang chạy và lịch đặt |
| **Reservations** | `POST /api/reservations` | Tạo lịch đặt trước và trừ tiền cọc |
| | `GET /api/reservations/me` | Lịch sử đặt trước của người dùng |
| | `POST /api/reservations/{reservation_id}/cancel` | Hủy lịch đặt trước và hoàn cọc (100% hoặc 50%) |
| **Sessions** | `POST /api/sessions/start` | Bắt đầu phiên sạc (User dùng JWT hoặc Khách vãng lai nhận `guest_token`) |
| | `POST /api/sessions/{session_id}/stop` | Dừng phiên sạc & thanh toán (khách vãng lai truyền header `X-Guest-Token`) |
| | `GET /api/sessions/active?charger_id=...` | Lấy phiên đang sạc hiện tại của một trụ |
| | `GET /api/sessions/me` | Lịch sử phiên sạc của người dùng |
| | `GET /api/sessions/{session_id}` | Chi tiết một phiên sạc |
| **Admin** | `GET /api/admin/overview` | Thống kê tổng quan toàn hệ thống |
| | `GET / POST /api/admin/stations` | Xem danh sách / tạo trạm sạc mới |
| | `GET / PUT / DELETE /api/admin/stations/{station_id}` | Chi tiết / cập nhật / xóa trạm sạc |
| | `POST /api/admin/stations/{station_id}/chargers` | Thêm trụ sạc vào trạm |
| | `PUT / DELETE /api/admin/chargers/{charger_id}` | Sửa mã trụ / xóa trụ chưa có lịch sử |
| | `POST /api/admin/chargers/{charger_id}/status` | Đổi trạng thái trụ (`available` / `offline`, tự ngắt phiên & hoàn cọc) |
| | `GET /api/admin/sessions` | Danh sách phiên sạc (mới nhất trước, hỗ trợ `limit`) |
| | `GET /api/admin/reservations` | Danh sách đặt trước (hỗ trợ `limit`) |
| | `GET /api/admin/payments` | Danh sách giao dịch thanh toán (hỗ trợ `limit`) |
