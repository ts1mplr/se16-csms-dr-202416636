# Tổng hợp Nhiệm vụ Kỹ thuật — CSMS

> Tài liệu này tổng hợp **định lượng thực tế** toàn bộ các hạng mục kỹ thuật đã triển khai trong repository **CSMS** (Dòng 43 checklist), làm cơ sở đối chiếu cho các hạng mục con (Backend API, Giao diện UI, Cơ sở dữ liệu, Tài liệu và Kiểm thử).

---

## 1. Bảng tổng hợp định lượng toàn dự án

| STT | Hạng mục kỹ thuật | Số lượng thực tế trong repo | Thành phần / Đường dẫn chính | Tài liệu chi tiết |
| :---: | --- | --- | --- | --- |
| 1 | **Xây dựng Backend API** | **30 endpoints** trên **6 routers** + `health`, **7 service modules** + **6 module truy vấn** (`db/queries/`) | `backend/app/routers/`, `backend/app/services/`, `backend/app/db/queries/`, `backend/app/main.py` | [`docs/api-reference.md`](./api-reference.md), [`docs/backend-design.md`](./backend-design.md) |
| 2 | **Xây dựng Giao diện UI** | **5 pages**, **6 components**, **1 context**, **1 hook**, **5 routes** | `frontend/app/src/pages/`, `frontend/app/src/components/`, `frontend/app/src/App.tsx` | [`frontend/app/src/App.tsx`](../frontend/app/src/App.tsx) |
| 3 | **Thiết kế Cơ sở dữ liệu** | **6 bảng** PostgreSQL, **3 index**, **1 unique constraint**, seed **14 trạm** | `backend/app/models/*.py`, `backend/app/db/session.py`, `backend/app/seed.py` | [`AGENTS.md`](../AGENTS.md) |
| 4 | **Viết Tài liệu kỹ thuật** | **16 file `.md`** *(trên nhánh `main`)* + tài liệu bổ sung trên các nhánh MR | `README.md`, `AGENTS.md`, `docs/*.md`, `tests/README.md` | [`docs/README.md`](./README.md) |
| 5 | **Kiểm thử & Đóng gói** | **1 bộ test tự động** (`8` ca `pytest` trong `tests/smoke/`) + `15` ca unit/kiến trúc (`backend/tests/`), **3 kịch bản E2E**, **Docker Compose** (3 service) | `tests/smoke/test_csms_e2e.py`, `backend/tests/`, `compose.yaml`, `Makefile`, `scripts/build.ps1` | [`docs/test-overview.md`](./test-overview.md), [`docs/build.md`](./build.md) |

---

## 2. Chi tiết từng nhóm nhiệm vụ kỹ thuật

### 2.1 Backend API (FastAPI + SQLAlchemy Async)

| Module Router / File | Số Endpoint | Các Endpoint chính |
| --- | :---: | --- |
| `backend/app/main.py` | **1** | `GET /api/health` |
| `backend/app/routers/auth.py` | **4** | `POST /register`, `POST /login`, `GET /me`, `POST /change-password` |
| `backend/app/routers/wallet.py` | **2** | `POST /topup`, `GET /payments` |
| `backend/app/routers/stations.py` | **2** | `GET ""` *(tìm kiếm tiếng Việt không dấu)*, `GET /{station_id}` |
| `backend/app/routers/reservations.py` | **3** | `POST ""`, `GET /me`, `POST /{reservation_id}/cancel` |
| `backend/app/routers/sessions.py` | **5** | `POST /start`, `POST /{session_id}/stop`, `GET /active`, `GET /me`, `GET /{session_id}` |
| `backend/app/routers/admin.py` | **13** | `GET /overview`, CRUD `/stations` (5), CRUD `/chargers` + `/status` (5), `GET /sessions`, `GET /reservations`, `GET /payments` |
| **Tổng cộng** | **30** | Phủ toàn bộ `UC-01` → `UC-09` và `EB-01` → `EB-08` |

### 2.2 Giao diện UI (React 19 + TypeScript + Tailwind CSS v4 + Leaflet)

| Nhóm thành phần | Số lượng | Chi tiết tệp nguồn (`frontend/app/src/`) |
| --- | :---: | --- |
| **Pages** | **5** | `MapPage.tsx` (`/`), `LoginPage.tsx` (`/login`), `RegisterPage.tsx` (`/register`), `ProfilePage.tsx` (`/profile`), `AdminPage.tsx` (`/admin`) |
| **Components** | **6** | `StationMap.tsx`, `ChargerCard.tsx`, `ReservationDialog.tsx`, `TopUpDialog.tsx`, `Navbar.tsx`, `StatusBadge.tsx` |
| **Context & Hooks** | **2** | `context/AuthContext.tsx`, `hooks/usePolling.ts` |
| **API & Utilities** | **4** | `api/client.ts`, `api/types.ts`, `lib/activeSession.ts`, `lib/format.ts` |

### 2.3 Cơ sở dữ liệu (PostgreSQL)

- **6 bảng ORM (`backend/app/models/`):**
  1. `users` (`User`) — tài khoản, `password_hash` Argon2, `is_admin`, `balance` (`NUMERIC(12, 2)` VND)
  2. `stations` (`Station`) — địa chỉ, tọa độ `(lat, lon)`, `price_per_hour` (`NUMERIC(10, 2)` VND/giờ)
  3. `chargers` (`Charger`) — `station_id`, `code`, `status` (`available` / `charging` / `offline`), ràng buộc `uq_charger_station_code`
  4. `reservations` (`Reservation`) — lịch đặt trước `start_time`, `end_time` (`TIMESTAMPTZ`), `deposit_amount`, `refund_amount`, `status` (`booked` / `closed`)
  5. `sessions` (`ChargingSession`) — phiên sạc của User (`user_id`) hoặc Khách vãng lai (`user_id = NULL`), `total_amount`, `status` (`charging` / `completed`)
  6. `payment` (`Payment`) — bản ghi thanh toán gắn `session_id` (`UNIQUE`), `amount`, `paid_at`
- **Cơ chế đồng bộ & Seed:** Khóa bi quan `SELECT ... FOR UPDATE` theo thứ tự `Charger → ChargingSession`; seed idempotent tài khoản `admin` và **14 trạm sạc** tại Hà Nội (`backend/app/seed.py`).

### 2.4 Kiểm thử & Hạ tầng Build/Deploy

- **Kiểm thử tự động:** `tests/smoke/test_csms_e2e.py` (`7 passed` với `pytest` + `httpx` trên PostgreSQL thật).
- **Kiểm tra tĩnh & Build:** `python -m compileall`, `oxlint` (`0 errors`), `tsc -b && vite build`, tự động hóa qua `Makefile` và `scripts/build.ps1`.
- **Triển khai:** `compose.yaml` đóng gói 3 container `db` (`postgres:18-alpine`), `backend` (FastAPI `:8000`), `frontend` (Nginx `:5173 → :80`).
