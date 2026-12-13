# Design Patterns — Tổng hợp Mẫu thiết kế trong CSMS

> Tài liệu này tổng hợp toàn bộ **Design Patterns & Kiến trúc phần mềm** được áp dụng thực tế trong hệ thống **CSMS** (Dòng 27 checklist), đối chiếu trực tiếp với mã nguồn Backend (`backend/app/`) và Frontend (`frontend/app/src/`).

---

## 1. Bảng tổng hợp các Design Pattern trong CSMS

| STT | Mẫu thiết kế / Kiến trúc | Nhóm | Vị trí áp dụng thực tế trong repo | Tài liệu chi tiết |
| :---: | --- | --- | --- | --- |
| 1 | **Singleton** | Creational (GoF) | `settings` (`config.py`), `engine` & `AsyncSessionLocal` (`database.py`), `ticker_loop` (`ticker.py`) | [`docs/design-pattern-singleton.md`](./design-pattern-singleton.md) |
| 2 | **Strategy** | Behavioral (GoF) | Chính sách hoàn cọc (`>=1h` 100%, `<1h` 50%, no-show 0%), đối soát phiên sạc (`Guest` / `User` / `Offline`), tính phí (`pricing.py`) | [`docs/design-pattern-strategy.md`](./design-pattern-strategy.md) |
| 3 | **Layered / MVC Architecture** | Architectural | Backend: `routers` → `services` → `models` → PostgreSQL; Frontend: `pages` → `components` → `api/client.ts` | [`docs/backend-design.md`](./backend-design.md), [`docs/component-diagram.md`](./component-diagram.md) |
| 4 | **Dependency Injection** | Structural / IoC | FastAPI `Depends()`: `get_db`, `get_optional_user`, `get_current_user`, `get_current_admin` (`backend/app/deps.py`) | Mục 4 bên dưới |
| 5 | **Repository / Data Access** | Enterprise | 6 SQLAlchemy ORM models (`backend/app/models/*.py`) kết hợp helper truy vấn tập trung `backend/app/services/lookups.py` | Mục 5 bên dưới |
| 6 | **Background Worker & Polling** *(thay thế Observer)* | Behavioral / Concurrency | Backend `ticker_loop` (`ticker.py`, mỗi 5s) + Frontend `usePolling` (`hooks/usePolling.ts`) | Mục 6 bên dưới |

---

## 2. Singleton Pattern

Hệ thống CSMS sử dụng Singleton ở cấp **module/process** cho các tài nguyên dùng chung toàn cục:
- **`settings` (`backend/app/config.py`):** Đọc biến môi trường một lần duy nhất (`DATABASE_URL`, `JWT_SECRET`, `TICK_INTERVAL_SECONDS`, `ADMIN_USERNAME`, ...).
- **`engine` & `AsyncSessionLocal` (`backend/app/database.py`):** Duy trì một connection pool `asyncpg` duy nhất cho toàn bộ ứng dụng FastAPI.
- **`ticker_loop` (`backend/app/services/ticker.py`):** Khởi chạy duy nhất một coroutine nền trong `lifespan` (`backend/app/main.py`).

👉 Xem phân tích chi tiết và kiểm chứng thực nghiệm tại [`docs/design-pattern-singleton.md`](./design-pattern-singleton.md).

---

## 3. Strategy Pattern

Các nghiệp vụ có nhiều nhánh chính sách theo vai trò và mốc thời gian được tách thành các nhánh/chiến lược rõ ràng:
- **Chính sách hoàn cọc (`UC-04`, `EB-03`):** Trước `>= 1 giờ` (100%), trước `< 1 giờ` (50%), quá `end_time` no-show (0%).
- **Chính sách đối soát phiên sạc (`UC-06`, `UC-08`, `UC-09`):** Khách vãng lai (`payment` sau sạc), User dùng `reservation` (kết thúc sớm hoàn cọc dư / quá giờ trừ thêm), Admin chuyển `offline` (miễn phí / hoàn 100%).
- **Một nguồn công thức duy nhất (`backend/app/services/pricing.py`):** `compute_amount(start, end, price_per_hour)` dùng chung cho mọi chiến lược.

👉 Xem thiết kế `Protocol` và phân tích chi tiết tại [`docs/design-pattern-strategy.md`](./design-pattern-strategy.md).

---

## 4. Layered / MVC Architecture & Dependency Injection

```mermaid
flowchart LR
    REQ["HTTP Request"] --> DEP["deps.py (DI: get_db, get_current_user, get_current_admin)"]
    DEP --> RTR["routers/*.py (Controller: validate Pydantic, HTTP status)"]
    RTR --> SVC["services/*.py (Business Logic + Transaction)"]
    SVC --> MDL["models/*.py + lookups.py (ORM / Data Access)"]
    MDL --> DB[("PostgreSQL")]
```

- **Tách biệt trách nhiệm:** Router không chứa logic tính tiền hay khóa giao dịch; mọi quy tắc nghiệp vụ nằm trong `services/` nên tái sử dụng được cho cả HTTP API lẫn `ticker.py`.
- **Dependency Injection (`backend/app/deps.py`):** Tách xác thực và phiên DB khỏi hàm xử lý endpoint thông qua `Depends(get_db)`, `Depends(get_optional_user)`, `Depends(get_current_user)` và `Depends(get_current_admin)`.
- **Frontend (`frontend/app/src/`):** Tách `pages/` (điều phối màn hình), `components/` (UI tái sử dụng), `context/AuthContext.tsx` (trạng thái đăng nhập toàn cục) và `api/client.ts` (lớp giao tiếp HTTP).

---

## 5. Repository / Query Helper Pattern

Thay vì lặp lại các câu truy vấn phức tạp (tìm lịch `booked` hiện tại, tìm `next_res` kế tiếp, khóa hàng `SELECT ... FOR UPDATE`) ở nhiều service:
- **6 ORM Models (`backend/app/models/`):** `User`, `Station`, `Charger`, `Reservation`, `ChargingSession`, `Payment` ánh xạ 1-1 tới 6 bảng PostgreSQL.
- **Query Helpers (`backend/app/services/lookups.py`):** Tập trung các hàm truy vấn dùng chung giữa `reservation_service.py`, `session_service.py`, `charger_service.py` và `ticker.py`, đảm bảo thứ tự khóa cố định `Charger → ChargingSession`.

---

## 6. Tại sao không dùng Observer / Event Bus nội bộ?

Trong CSMS, các thay đổi trạng thái (trừ cọc, hoàn tiền vào ví, ngắt phiên sạc, đóng `reservation`, ghi `payment` và đổi trạng thái `charger`) **phải đảm bảo tính nguyên tử (ACID)** trong **cùng một database transaction** (đặc biệt ở `UC-09` khi Admin bật `offline`).

Do đó, hệ thống **không** tách các side-effect ra Event/Observer bất đồng bộ mà:
1. Gọi đồng bộ các bước đối soát trong cùng một transaction (`settle_session`, `set_charger_offline`).
2. Dùng **Background Worker (`ticker.py`)** định kỳ `5 giây` để xử lý các sự kiện theo mốc thời gian thực (`UC-07`, `EB-02`, `EB-03`).
3. Dùng **Polling Hook (`usePolling.ts`)** trên Frontend để đồng bộ giao diện bản đồ và phiên sạc theo thời gian thực.
