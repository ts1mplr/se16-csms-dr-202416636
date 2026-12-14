# Design Patterns — Tổng hợp Mẫu thiết kế trong CSMS

> Tài liệu này tổng hợp toàn bộ **Design Patterns & Kiến trúc phần mềm** được áp dụng thực tế trong hệ thống **CSMS** (dòng 27–32 trong file checklist bàn giao), đối chiếu trực tiếp với mã nguồn Backend (`backend/app/`) và Frontend (`frontend/app/src/`).
>
> ⚠️ **Lưu ý:** file Excel mẫu được viết cho dự án **Spring Boot + MySQL**; CSMS dùng **FastAPI + PostgreSQL**, nên một số mục (Repository kiểu `JpaRepository`, Observer với `ApplicationEventPublisher`) **không có tương đương 1-1**. Toàn bộ phần giải thích và bảng ánh xạ Spring Boot → FastAPI nằm ở [`docs/design-patterns-fastapi.md`](./design-patterns-fastapi.md).

---

## 1. Bảng tổng hợp các Design Pattern trong CSMS

| STT | Mẫu thiết kế / Kiến trúc | Nhóm | Vị trí áp dụng thực tế trong repo | Tài liệu chi tiết |
| :---: | --- | --- | --- | --- |
| 1 | **Singleton** | Creational (GoF) | `settings` + `get_settings` (`core/config.py`), `engine` & `AsyncSessionLocal` (`db/session.py`), `ticker_loop` (`services/ticker.py`) | [`design-pattern-singleton.md`](./design-pattern-singleton.md) |
| 2 | **Strategy** | Behavioral (GoF) | `services/refund.py`: `RefundStrategy` Protocol + 4 chiến lược (huỷ ≥1h 100%, huỷ <1h 50%, no-show 0%, admin offline 100%) | [`design-pattern-strategy.md`](./design-pattern-strategy.md) |
| 3 | **Layered / MVC Architecture** | Architectural | Backend: `routers` → `services` → `db/queries` → `models` → PostgreSQL; Frontend: `pages` → `components` → `api/client.ts` | Mục 4 bên dưới |
| 4 | **Dependency Injection** | Structural / IoC | FastAPI `Depends()`: `get_db`, `get_optional_user`, `get_current_user`, `get_current_admin` (`deps.py`) | Mục 4 bên dưới |
| 5 | **Data Access (hàm truy vấn)** | Enterprise | 6 ORM model (`models/*.py`) + 6 module hàm truy vấn trong `db/queries/` | Mục 5 bên dưới |
| 6 | **Unit of Work / Transaction** | Enterprise | `transaction(db)` context manager trong `db/transaction.py`, dùng thay `@Transactional` | Mục 5 bên dưới |
| 7 | **Background Worker & Polling** *(thay thế Observer)* | Behavioral / Concurrency | `ticker_loop` (`services/ticker.py`, mỗi 5s) + `usePolling` (`hooks/usePolling.ts`) | Mục 6 bên dưới |

---

## 2. Singleton Pattern

Hệ thống CSMS sử dụng Singleton ở cấp **module/process** cho các tài nguyên dùng chung toàn cục:
- **`settings` (`backend/app/core/config.py`):** Đọc biến môi trường một lần duy nhất (`DATABASE_URL`, `JWT_SECRET`, `TICK_INTERVAL_SECONDS`, `ADMIN_USERNAME`, ...). Hàm `get_settings()` gắn `@lru_cache` để tiêm qua `Depends(get_settings)` và ghi đè được trong test.
- **`engine` & `AsyncSessionLocal` (`backend/app/db/session.py`):** Duy trì một connection pool `asyncpg` duy nhất cho toàn bộ ứng dụng FastAPI.
- **`ticker_loop` (`backend/app/services/ticker.py`):** Khởi chạy duy nhất một coroutine nền trong `lifespan` (`backend/app/main.py`).

👉 Xem phân tích chi tiết và kiểm chứng thực nghiệm tại [`docs/design-pattern-singleton.md`](./design-pattern-singleton.md).

---

## 3. Strategy Pattern

Chính sách hoàn cọc được tách thành module riêng `backend/app/services/refund.py` thay vì các câu `if/else` rải rác:

| Chiến lược | Điều kiện | Tỷ lệ hoàn | Hằng số |
| --- | --- | --- | --- |
| `FullRefundStrategy` | Huỷ khi còn ≥ 1 giờ tới `start_time` | 100% cọc | `CANCEL_FULL_REFUND` |
| `HalfRefundStrategy` | Huỷ khi còn < 1 giờ | 50% cọc | `CANCEL_HALF_REFUND` |
| `NoShowForfeitStrategy` | Quá `end_time` không tới sạc (EB-03) | 0% | `NO_SHOW_FORFEIT` |
| `ForcedRefundStrategy` | Admin chuyển trụ sang `offline` (UC-09) | 100% | `FORCED_REFUND` |

Hợp đồng chung dùng `typing.Protocol` (`RefundStrategy`), các chiến lược đăng ký trong dict `REFUND_STRATEGIES`, và hàm `select_cancel_refund_strategy(remaining_seconds)` chọn chiến lược theo thời gian còn lại.

Ngoài ra còn nhánh chính sách đối soát phiên sạc trong `session_service.settle_session()`: Khách vãng lai, User dùng `reservation` (kết thúc sớm hoàn cọc dư / quá giờ trừ thêm), Admin chuyển `offline` (miễn phí + hoàn 100%), với công thức duy nhất `compute_amount()` trong `services/pricing.py`.

👉 Xem thiết kế `Protocol` và phân tích chi tiết tại [`docs/design-pattern-strategy.md`](./design-pattern-strategy.md).

---

## 4. Layered / MVC Architecture & Dependency Injection

```mermaid
flowchart LR
    REQ["HTTP Request"] --> DEP["deps.py<br/>Depends(get_db, get_current_user, get_current_admin)"]
    DEP --> RTR["routers/*.py<br/>Controller: Pydantic validate, HTTP status"]
    RTR --> SVC["services/*.py<br/>Business logic + transaction(db)"]
    SVC --> QRY["db/queries/*.py<br/>Hàm truy vấn async(session)"]
    QRY --> MDL["models/*.py<br/>SQLAlchemy ORM"]
    MDL --> DB[("PostgreSQL")]
```

- **Tách biệt trách nhiệm:** Router không chứa logic tính tiền hay khóa giao dịch; mọi quy tắc nghiệp vụ nằm trong `services/` nên tái sử dụng được cho cả HTTP API lẫn `ticker.py`.
- **Dependency Injection (`backend/app/deps.py`):** Tách xác thực và phiên DB khỏi hàm xử lý endpoint thông qua các alias sẵn dùng `DbSession`, `OptionalUser`, `CurrentUser`, `CurrentAdmin`.
- **Frontend (`frontend/app/src/`):** Tách `pages/` (điều phối màn hình), `components/` (UI tái sử dụng), `context/AuthContext.tsx` (trạng thái đăng nhập toàn cục) và `api/client.ts` (lớp giao tiếp HTTP).

---

## 5. Data Access — hàm truy vấn thay cho Repository Pattern

Thay vì mô phỏng `JpaRepository` của Spring (lớp `BaseRepository` + 6 lớp `*Repository(db)` — hình thức **lai tạp** không mang lợi ích trong FastAPI), CSMS dùng **hàm module thuần**:

- **6 ORM Models (`backend/app/models/`):** `User`, `Station`, `Charger`, `Reservation`, `ChargingSession`, `Payment` ánh xạ 1-1 tới 6 bảng PostgreSQL. Model chỉ mô tả bảng/cột, không chứa logic truy vấn.
- **6 module truy vấn (`backend/app/db/queries/`):** `users.py`, `stations.py`, `chargers.py`, `reservations.py`, `sessions.py`, `payments.py` — mỗi hàm async nhận `AsyncSession` ở tham số đầu. Tập trung các truy vấn dùng chung (tìm lịch `booked` hiện tại, tìm `next_res`, khóa hàng `SELECT ... FOR UPDATE`), bảo đảm thứ tự khóa cố định `Charger → ChargingSession` để tránh deadlock.
- **Unit of Work (`backend/app/db/transaction.py`):** `async with transaction(db):` commit khi thành công, rollback khi có exception — thay cho `@Transactional` của Spring.

Quy ước ràng buộc được kiểm tra tự động bởi `backend/tests/test_architecture.py`: chỉ `db/queries/` được gọi `select()`/`db.scalar()`/`db.execute()`; router/service không tạo `*Repository(db)`; thư mục `app/repositories` không tồn tại.

---

## 6. Tại sao không dùng Observer / Event Bus nội bộ?

Trong CSMS, các thay đổi trạng thái (trừ cọc, hoàn tiền vào ví, ngắt phiên sạc, đóng `reservation`, ghi `payment` và đổi trạng thái `charger`) **phải đảm bảo tính nguyên tử (ACID)** trong **cùng một database transaction** (đặc biệt ở `UC-09` khi Admin bật `offline`).

Do đó, hệ thống **không** tách các side-effect ra Event/Observer bất đồng bộ mà:
1. Gọi đồng bộ các bước đối soát trong cùng một transaction (`settle_session`, `set_offline`, bọc trong `transaction(db)`).
2. Dùng **Background Worker (`ticker.py`)** định kỳ `5 giây` để xử lý các sự kiện theo mốc thời gian thực (`UC-07`, `EB-02`, `EB-03`).
3. Dùng **Polling Hook (`usePolling.ts`)** trên Frontend để đồng bộ giao diện bản đồ và phiên sạc theo thời gian thực.

👉 Lý do chi tiết và cách bổ sung nếu bắt buộc: [`docs/design-patterns-fastapi.md` §5](./design-patterns-fastapi.md#5-observer-vì-sao-csms-không-dùng).
