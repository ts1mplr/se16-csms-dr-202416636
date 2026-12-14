# Kiến trúc phân tầng (MVC Architecture) — CSMS

Tài liệu này mô tả cách áp dụng **kiến trúc MVC / phân tầng (Layered Architecture)** trong hệ thống CSMS (Dòng 29 checklist bàn giao), đối chiếu trực tiếp giữa mô hình MVC kinh điển với cấu trúc **FastAPI Backend** và **React SPA Frontend** thực tế trong mã nguồn.

---

## 1. Ánh xạ mô hình MVC vào CSMS

CSMS tách biệt **Presentation (View)** ở Frontend SPA với **Controller / Business / Data (Model)** ở Backend REST API, giao tiếp qua HTTP JSON (`/api/*`).

| Thành phần MVC | Vai trò ở Frontend (`frontend/app/src/`) | Vai trò ở Backend (`backend/app/`) |
| --- | --- | --- |
| **View** | `pages/` (`MapPage`, `LoginPage`, `RegisterPage`, `ProfilePage`, `AdminPage`) + `components/` (`StationMap`, `ChargerCard`, `ReservationDialog`, `TopUpDialog`, `Navbar`, `StatusBadge`) | JSON Response + OpenAPI/Swagger UI (`/docs`) |
| **Controller** | Event handlers, `AuthContext` (`context/AuthContext.tsx`), `usePolling` (`hooks/usePolling.ts`), fetch wrapper (`api/client.ts`) | **Routers** (`routers/auth.py`, `wallet.py`, `stations.py`, `reservations.py`, `sessions.py`, `admin.py`) + **Dependencies** (`deps.py`) |
| **Service (Business Layer)** | Helper định dạng & phiên lưu tạm (`lib/format.ts`, `lib/activeSession.ts`) | **Services** (`services/reservation_service.py`, `session_service.py`, `charger_service.py`, `station_service.py`, `pricing.py`, `refund.py`, `ticker.py`) |
| **Data Access** | Gọi `api<T>()` qua `api/client.ts` | **Queries** (`db/queries/{users,stations,chargers,reservations,sessions,payments}.py`) — hàm async nhận `AsyncSession`, thay cho Repository Pattern kiểu Spring |
| **Model** | TypeScript interfaces (`api/types.ts`) | **ORM Models** (`models/user.py`, `station.py`, `charger.py`, `reservation.py`, `session.py`, `payment.py`) + **Pydantic Schemas** (`schemas/__init__.py`) |

---

## 2. Sơ đồ luồng xử lý giữa các tầng

```mermaid
flowchart LR
    subgraph View["View (React SPA)"]
        Pages["pages/*.tsx<br/>MapPage · ProfilePage · AdminPage ..."]
        Components["components/*.tsx<br/>StationMap · ChargerCard · Dialogs"]
        State["context/AuthContext.tsx<br/>hooks/usePolling.ts"]
        ApiClient["api/client.ts<br/>(HTTP JSON + Bearer / X-Guest-Token)"]
        Pages --> Components
        Pages --> State
        Pages --> ApiClient
        Components --> ApiClient
    end

    subgraph Controller["Controller (FastAPI Routers)"]
        Routers["routers/*.py<br/>6 nhóm endpoint"]
        Deps["deps.py<br/>get_optional_user · get_current_user · get_current_admin"]
        Schemas["schemas/__init__.py<br/>Pydantic v2 In/Out"]
        Routers --> Deps
        Routers --> Schemas
    end

    subgraph Service["Service Layer (Nghiệp vụ & Giao dịch)"]
        Biz["reservation_service · session_service<br/>charger_service · station_service<br/>pricing · refund"]
        Ticker["ticker.py (nền mỗi 5s)"]
        Ticker --> Biz
    end

    subgraph DataAccess["Data Access (hàm truy vấn thuần FastAPI)"]
        Queries["db/queries/*.py<br/>users · stations · chargers<br/>reservations · sessions · payments"]
        Tx["db/transaction.py<br/>transaction(db)"]
    end

    subgraph Model["Model & Persistence"]
        ORM["models/*.py (SQLAlchemy Async)<br/>User · Station · Charger<br/>Reservation · ChargingSession · Payment"]
        DB[("PostgreSQL")]
        ORM --> DB
    end

    ApiClient -- "REST /api/*" --> Routers
    Routers --> Biz
    Biz --> Queries
    Biz --> Tx
    Queries --> ORM
```

---

## 3. Trách nhiệm chi tiết từng tầng

### 3.1 Backend (`backend/app/`)
1. **Controller / Router (`routers/`):**
   - Khai báo route, HTTP status code, validate payload bằng Pydantic v2 (`schemas/__init__.py`), inject `AsyncSession` qua `db.session.get_db` và user qua `deps.py`.
   - Không chứa logic tính tiền, khóa dòng hay vòng đời phiên; không gọi `select()`/`db.execute()`; chỉ điều phối sang `services/`.
2. **Service (`services/`):**
   - Chứa toàn bộ nghiệp vụ: tính tiền tập trung tại `pricing.py` (`money`, `compute_amount`), chính sách hoàn cọc theo Strategy Pattern tại `refund.py`, đặt/hủy lịch tại `reservation_service.py`, mở/dừng/quyết toán phiên tại `session_service.py`, chuyển trạng thái trụ tại `charger_service.py`, dựng read model trạm/trụ tại `station_service.py`.
   - Quản lý transaction qua `async with transaction(db)` ([`db/transaction.py`](../backend/app/db/transaction.py)) và khóa bi quan `SELECT ... FOR UPDATE` trên `Charger` / `ChargingSession`.
   - Tái sử dụng chung giữa **Router** (tác động từ người dùng) và **Ticker** (`ticker.py`, tác động theo thời gian thực).
3. **Data Access (`db/queries/`) & Model/Schema:**
   - `db/queries/` gom các truy vấn theo bảng thành **hàm async nhận `AsyncSession`** — điểm DUY NHẤT gọi `select()`, `db.scalar()`, `db.execute()`. Đây là kiến trúc FastAPI thuần, không dùng Repository Pattern kiểu Spring ([giải thích](./design-patterns-fastapi.md)).
   - `models/` ánh xạ 6 bảng PostgreSQL thông qua `Base(DeclarativeBase)` trong [`db/session.py`](../backend/app/db/session.py).
   - `schemas/__init__.py` tách biệt cấu trúc dữ liệu giao tiếp API khỏi cấu trúc bảng DB (`ConfigDict(from_attributes=True)`).

### 3.2 Frontend (`frontend/app/src/`)
1. **View (`pages/` & `components/`):**
   - Chỉ lo hiển thị dữ liệu, form nhập và gọi callback; không gọi `fetch` trực tiếp rải rác mà đi qua `api<T>()` trong [`api/client.ts`](../frontend/app/src/api/client.ts).
2. **State & Side-effect (`context/`, `hooks/`):**
   - [`AuthContext.tsx`](../frontend/app/src/context/AuthContext.tsx) quản lý trạng thái đăng nhập, JWT token (`csms_token`) và số dư ví dùng chung toàn ứng dụng.
   - [`usePolling.ts`](../frontend/app/src/hooks/usePolling.ts) đồng bộ trạng thái trạm/phiên định kỳ `5000ms` khi tab trình duyệt đang hiển thị (`document.visibilityState === 'visible'`).

---

## 4. Truy vết một luồng thực tế qua các tầng (`POST /api/reservations`)

1. **View:** Người dùng chọn trụ trong [`ChargerCard.tsx`](../frontend/app/src/components/ChargerCard.tsx) → mở [`ReservationDialog.tsx`](../frontend/app/src/components/ReservationDialog.tsx) → nhập `start_time`, `end_time` → gọi `api<Reservation>('/reservations', { method: 'POST', ... })`.
2. **Controller:** [`routers/reservations.py`](../backend/app/routers/reservations.py) (`create_reservation`) xác thực `CurrentUser` qua `deps.get_current_user`, kiểm tra kiểu `ReservationCreateIn` và chuyển tiếp vào `reservation_service.create_reservation()`.
3. **Service:** `reservation_service.create_reservation()` khóa trụ bằng `SELECT ... FOR UPDATE`, kiểm tra thời lượng (`15 phút`–`24 giờ`), kiểm tra báo trước `>= 1 giờ`, kiểm tra trùng lịch `booked` (`queries.reservations.has_overlap`), tính `deposit_amount` bằng `pricing.compute_amount()`, trừ `users.balance` và commit qua `async with transaction(db)`.
4. **Data Access & Model:** `queries.reservations.create_reservation` tạo entity, SQLAlchemy ghi bản ghi mới vào bảng `reservations` (`models/reservation.py`) và cập nhật `users` (`models/user.py`).
5. **View cập nhật:** Frontend gọi `refresh()` trên `AuthContext` để cập nhật số dư ví mới trên [`Navbar.tsx`](../frontend/app/src/components/Navbar.tsx) và reload danh sách lịch trên [`MapPage.tsx`](../frontend/app/src/pages/MapPage.tsx).
