# Integration Test Cases — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện — Giả lập)

> Tài liệu này đặc tả **bộ ca kiểm thử tích hợp (Integration Test Cases)** cho hệ thống **CSMS** (Dòng 19 checklist), kiểm chứng sự phối hợp giữa **Frontend SPA ↔ Nginx/Vite Proxy ↔ FastAPI Routers ↔ Service Layer ↔ PostgreSQL (`SELECT ... FOR UPDATE`) ↔ Background Ticker**.
>
> Tham chiếu bộ test tự động thực thi: [`tests/smoke/test_csms_e2e.py`](../tests/smoke/test_csms_e2e.py) và tổng quan tại [`docs/test-overview.md`](./test-overview.md).

---

## 1. Phạm vi & Môi trường kiểm thử tích hợp

| Thành phần tích hợp | Cơ chế kiểm thử | Điều kiện tiên quyết |
| --- | --- | --- |
| **FastAPI App + PostgreSQL (`asyncpg`)** | `httpx.AsyncClient` gọi qua ASGI / HTTP thật trên `uvicorn` kết nối PostgreSQL 18 | Có PostgreSQL chạy sẵn (`DATABASE_URL`), `lifespan` tự tạo 6 bảng & seed 14 trạm + tài khoản `admin` |
| **Auth / JWT / Guest HMAC** | Kiểm tra header `Authorization: Bearer <jwt>` và `X-Guest-Token` giữa `deps.py`, `security.py` và `sessions.py` | Biến môi trường `JWT_SECRET`, `ADMIN_USERNAME`, `ADMIN_PASSWORD` |
| **Concurrency (`SELECT ... FOR UPDATE`)** | Gửi đồng thời 2 request `asyncio.gather` / `ThreadPoolExecutor` trên cùng `charger_id` | PostgreSQL transaction isolation mặc định (`READ COMMITTED`) |
| **Background Ticker (`ticker.py`)** | Gọi `run_tick_once(db, now)` hoặc chạy stack với `TICK_INTERVAL_SECONDS=2` | Dữ liệu phiên/đặt chỗ có mốc thời gian tương ứng |
| **Frontend ↔ Nginx ↔ Backend** | Chạy `docker compose up -d`, gọi `/api/*` qua cổng `:5173` (Nginx `proxy_pass`) | Stack 3 container `db`, `backend`, `frontend` đều `Up` |

---

## 2. Danh sách Integration Test Cases (`IT-01` → `IT-16`)

### 2.1 Nhóm Auth, Wallet & Stations (`IT-01` → `IT-04`)

| Mã ca | Tên ca kiểm thử | Luồng tích hợp | Dữ liệu đầu vào | Kết quả mong đợi | Truy vết |
| --- | --- | --- | --- | --- | --- |
| **IT-01** | Startup lifespan & Seed idempotent | `main.py` → `db/session.py` → `seed.py` → PostgreSQL | Khởi động backend 2 lần liên tiếp | Tạo đủ 6 bảng; seed đúng 1 tài khoản `admin` và 14 trạm (38 trụ) không bị nhân đôi | `S1-02`, `S1-03` |
| **IT-02** | Đăng ký, Đăng nhập & Nạp tiền ví | `POST /api/auth/register` → `/login` → `POST /api/wallet/topup` → `GET /api/auth/me` | `username` mới, `topup = 500000` | Trả `201`/`200`, JWT hợp lệ, `users.balance` lưu PostgreSQL tăng đúng `500000.00` VND | `UC-01` |
| **IT-03** | Tìm kiếm trạm tiếng Việt không dấu | `GET /api/stations?q=...` → `stations.py` → PostgreSQL | `q="ho tay"`, `q="HỒ TÂY"` | Cả 2 query trả về cùng trạm Hồ Tây với tọa độ `lat`, `lon` và `price_per_hour` | `UC-02` |
| **IT-04** | Phân quyền Admin trên endpoint quản trị | `GET /api/admin/overview` với JWT User thường vs JWT Admin | User token (`is_admin=false`) và Admin token (`is_admin=true`) | User thường nhận `403 Forbidden`; Admin nhận `200 OK` kèm thống kê tổng hợp từ DB | `UC-09` |

### 2.2 Nhóm Reservations & Concurrency (`IT-05` → `IT-08`)

| Mã ca | Tên ca kiểm thử | Luồng tích hợp | Dữ liệu đầu vào | Kết quả mong đợi | Truy vết |
| --- | --- | --- | --- | --- | --- |
| **IT-05** | Đặt trước thành công & Trừ cọc vào ví | `POST /api/reservations` → `reservation_service` → `pricing` → PostgreSQL | Trụ `available`, đặt `1 giờ` (trước `>= 1h`), `price_per_hour = 30000`, `balance = 100000` | Trả `201`, tạo bản ghi `reservations` (`status='booked'`, `deposit_amount=30000.00`), `users.balance` còn `70000.00` | `UC-03` |
| **IT-06** | Chặn đặt trùng khung giờ & Tranh chấp đồng thời | 2 request `POST /api/reservations` chạy song song cùng `charger_id` và khung giờ giao nhau | 2 user có đủ số dư cùng gửi đồng thời | Đúng **1 request** thành công (`201`), request còn lại bị chặn bởi `SELECT ... FOR UPDATE` và trả `409 Conflict`; ví user thất bại không bị trừ | `UC-03`, `EB-07` |
| **IT-07** | Hủy lịch trước `>= 1 giờ` hoàn 100% cọc | `POST /api/reservations/{id}/cancel` → PostgreSQL | Lịch đặt còn `2 giờ` tới `start_time`, `deposit = 30000` | Trả `200`, `refund_amount = 30000.00`, `status = 'closed'`, `users.balance` được cộng lại đủ `30000.00` | `UC-04` |
| **IT-08** | Hủy lịch trước `< 1 giờ` hoàn 50% cọc | `POST /api/reservations/{id}/cancel` → PostgreSQL | Lịch đặt còn `30 phút` tới `start_time`, `deposit = 30000` | Trả `200`, `refund_amount = 15000.00`, `status = 'closed'`, `users.balance` cộng lại `15000.00` | `UC-04` |

### 2.3 Nhóm Sessions & Guest HMAC (`IT-09` → `IT-12`)

| Mã ca | Tên ca kiểm thử | Luồng tích hợp | Dữ liệu đầu vào | Kết quả mong đợi | Truy vết |
| --- | --- | --- | --- | --- | --- |
| **IT-09** | Khách vãng lai sạc & Dừng bằng `X-Guest-Token` | `POST /api/sessions/start` (no auth) → `POST /api/sessions/{id}/stop` | Không có lịch đặt trong 15 phút tới | `start` trả `201` kèm `guest_token` + `charger.status='charging'`; gọi `stop` thiếu/sai token trả `403`; đúng `X-Guest-Token` trả `200`, ghi `payment` (`user_id=NULL`), trụ về `available` | `UC-05`, `UC-06` |
| **IT-10** | Chặn Khách vãng lai khi `< 15 phút` tới lịch đặt | `POST /api/sessions/start` (no auth) → `session_service` → PostgreSQL | Trụ có `reservation` `booked` bắt đầu sau `10 phút` | Trả `409 Conflict`, không tạo `sessions`, trụ giữ nguyên `available` | `UC-05`, `EB-01` |
| **IT-11** | User kết thúc sớm trong khung giờ đặt | `POST /api/sessions/start` → `POST /api/sessions/{id}/stop` (Bearer JWT) | Đặt `03:00–04:00` (`deposit=30000`), sạc từ `03:00` đến `03:30` | `actual_paid ≈ 15000`, `refund_amount ≈ 15000` hoàn vào `users.balance`, `reservation.status='closed'`, trụ `available` ngay | `UC-06`, `EB-05` |
| **IT-12** | Chủ lịch đến muộn vẫn sạc được & Chặn người khác | `POST /api/sessions/start` trong khung giờ đang giữ chỗ | User khác/Guest cố sạc lúc `03:20` trong lịch `03:00–04:00`; sau đó chủ lịch bắt đầu sạc | User khác/Guest bị chặn `403`; chủ lịch bắt đầu sạc thành công `201` | `UC-05`, `EB-04` |

### 2.4 Nhóm Background Ticker & Admin Offline (`IT-13` → `IT-16`)

| Mã ca | Tên ca kiểm thử | Luồng tích hợp | Dữ liệu đầu vào | Kết quả mong đợi | Truy vết |
| --- | --- | --- | --- | --- | --- |
| **IT-13** | Ticker ngắt phiên khi chạm `next_res.start_time` | `ticker.run_tick_once` → `settle_session` → PostgreSQL | Guest đang sạc từ `03:45`, có lịch đặt kế tiếp lúc `04:00`, chạy ticker với `now = 04:00:01` | Phiên Guest bị ngắt với `end_time = 04:00:00`, ghi `payment`, trụ chuyển `available` sẵn sàng cho chủ lịch `04:00` | `UC-07`, `EB-02` |
| **IT-14** | Sạc quá giờ đặt & Ngắt tại lượt đặt kế tiếp | `ticker.run_tick_once` tại `04:05` và `04:15` | User A đặt `03:00–04:00`, User B đặt `04:15–05:00`, User A vẫn đang sạc | Tại `04:05` phiên User A **tiếp tục chạy** (`charging`); tại `04:15` bị ngắt tại `04:15`, trừ thêm `extra_amount` vượt cọc vào ví User A | `UC-08`, `EB-06` |
| **IT-15** | Ticker thu 100% cọc lịch No-show | `ticker.run_tick_once` → `forfeit_no_show` → PostgreSQL | Lịch `booked` `03:00–04:00` không có phiên sạc, chạy ticker lúc `04:01` | `reservation.status = 'closed'`, `refund_amount = 0.00`, trụ được giải phóng về `available` | `EB-03` |
| **IT-16** | Admin chuyển trụ `offline` nguyên tử | `POST /api/admin/chargers/{id}/status` (`{"status": "offline"}`) | Trụ đang có 1 phiên `charging` (User hoặc Guest) VÀ 1 lịch `booked` sắp tới | Trong 1 transaction: ngắt phiên (hoàn 100% cho User / `0 ₫` cho Guest), hoàn 100% cọc mọi lịch `booked` sang `closed`, trụ chuyển `offline` | `UC-09`, `EB-08` |

---

## 3. Cách thực thi kiểm thử tích hợp

### 3.1 Chạy bộ kiểm thử tự động hiện có (`pytest`)

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt pytest httpx

DATABASE_URL="postgresql+asyncpg://csms:csms@localhost:5433/csms" \
ADMIN_PASSWORD="123456" \
  .venv/bin/pytest ../tests/smoke/test_csms_e2e.py -v
```

### 3.2 Kiểm tra tích hợp qua Docker Compose (FE ↔ Nginx ↔ BE ↔ DB)

```bash
cp .env.example .env
docker compose up --build -d
curl http://localhost:5173/api/health
# Bản public (đã triển khai):
curl https://csms.anhduclee.io.vn/api/health
# Kết quả mong đợi: {"status":"ok"}
```
