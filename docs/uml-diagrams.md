# UML Diagrams & Kiến trúc tổng quan — CSMS

Tài liệu này là mục tổng hợp chung cho nhóm biểu đồ **UML Diagrams** (Dòng 7 checklist), trình bày bức tranh kiến trúc tổng thể của hệ thống **CSMS — Quản lý Trạm Sạc Xe Điện (Giả lập)** và điều phối liên kết tới 6 loại sơ đồ UML chi tiết của dự án.

---

## 1. Kiến trúc tổng quan hệ thống

Hệ thống được tổ chức theo mô hình 3 tầng tách biệt, chạy qua Docker Compose (`compose.yaml`):

| Tầng | Thành phần | Công nghệ / Cấu hình thực tế | Đường dẫn nguồn |
| --- | --- | --- | --- |
| **Presentation** | SPA Frontend & Reverse Proxy | React 19, TypeScript, Vite 8, Tailwind CSS v4, Leaflet (`react-leaflet`), phục vụ qua Nginx (`:5173 -> :80`) | [`frontend/app/`](../frontend/app/) |
| **Application** | REST API & Background Ticker | Python 3.12, FastAPI, SQLAlchemy asyncio, Pydantic v2, Argon2 (`pwdlib`), JWT (`python-jose`), chạy ở `:8000` (Docker) hoặc `:8001` (dev) | [`backend/app/`](../backend/app/) |
| **Data** | Cơ sở dữ liệu quan hệ | PostgreSQL (`postgres:18-alpine`), 6 bảng, cột thời gian `TIMESTAMPTZ` (UTC), khóa bi quan `SELECT ... FOR UPDATE` | [`backend/app/models/`](../backend/app/models/) |

### Sơ đồ khối kiến trúc (High-Level Architecture)

```mermaid
flowchart LR
    Actor["User / Guest / Admin (Trình duyệt)"] -->|"HTTP :5173"| Nginx["Nginx Reverse Proxy + Static SPA"]
    Nginx -->|"/api/* (proxy_pass)"| API["FastAPI App (:8000)"]

    subgraph Backend["Backend (backend/app)"]
        API --> Auth["deps.py + security.py (JWT / HMAC X-Guest-Token)"]
        API --> Routers["6 Routers (auth, wallet, stations, reservations, sessions, admin)"]
        Routers --> Services["Services (reservation, session, charger, station, pricing, refund)"]
        Ticker["Background Ticker (mỗi 5 giây)"] --> Services
    end

    Services -->|"asyncpg + SELECT ... FOR UPDATE"| DB[("PostgreSQL (6 bảng)")]
```

### Các quyết định kiến trúc chính trong mã nguồn
- **Phân tách vai trò truy cập (`backend/app/deps.py`, `backend/app/security.py`):**
  - User đã đăng nhập dùng JWT Bearer Token (`create_access_token`).
  - Admin kiểm tra cờ `is_admin` qua dependency `get_current_admin`.
  - Khách vãng lai (`user_id = NULL`) không cần đăng nhập; backend phát hành `guest_token` dạng HMAC-SHA256 stateless từ `session_id` + `start_time` và kiểm tra qua header `X-Guest-Token`.
- **Đồng bộ trạng thái và chống tranh chấp (`SELECT ... FOR UPDATE`):**
  - Mọi thao tác thay đổi số dư ví, đặt/hủy chỗ, bật/tắt phiên sạc và chuyển trụ `offline` đều khóa dòng `Charger` và `ChargingSession` theo thứ tự cố định `Charger -> ChargingSession` (`session_service.py`, `ticker.py`) để tránh deadlock.
- **Tác vụ nền thời gian thực (`backend/app/services/ticker.py`):**
  - Chạy trong `lifespan` của `backend/app/main.py` theo chu kỳ `TICK_INTERVAL_SECONDS` (mặc định `5` giây): tự động ngắt phiên khi chạm `start_time` lượt đặt kế tiếp, ngắt phiên vượt 2 giờ, thu cọc lịch no-show và đồng bộ trạng thái trụ.

---

## 2. Danh mục tổng hợp 6 loại sơ đồ UML

Bảng dưới đây quy hoạch vị trí và phạm vi nội dung cho 6 sơ đồ UML chi tiết của dự án. Các thành viên phụ trách từng sơ đồ con tạo/cập nhật đúng đường dẫn tương ứng để tránh conflict khi merge.

| STT | Loại sơ đồ | Tài liệu chi tiết | Phạm vi nội dung chính trong CSMS | Trạng thái |
| --- | --- | --- | --- | --- |
| 1 | **Use Case Diagram** | `docs/use-case-diagram.md` *(chưa gộp)* | 3 tác nhân người dùng (`Guest`, `User`, `Admin`) + tác nhân hệ thống (`Ticker`) và 9 ca sử dụng `UC-01`..`UC-09` trong [`AGENTS.md`](../AGENTS.md) | Đang chờ thành viên nhánh con |
| 2 | **Activity Diagram** | `docs/activity-diagram.md` *(chưa gộp)* | Luồng đặt chỗ & hoàn cọc (`>= 1h` hoàn 100%, `< 1h` hoàn 50%), luồng sạc User/Guest, luồng chuyển trụ `offline` và chu kỳ `ticker` | Đang chờ thành viên nhánh con |
| 3 | **Class Diagram** | `docs/class-diagram.md` *(chưa gộp)* | 6 entity ORM (`User`, `Station`, `Charger`, `Reservation`, `ChargingSession`, `Payment`), Pydantic schemas và các module tầng service | Đang chờ thành viên nhánh con |
| 4 | **Sequence Diagram** | [`docs/component-diagram.md`](./component-diagram.md) *(đã có phần Sequence)* | Tương tác FE → Router → Service → DB cho đặt chỗ, sạc User/Guest, ticker ngắt phiên, admin tắt trụ | Đã có phần chính trong `component-diagram.md` |
| 5 | **Component Diagram** | [`docs/component-diagram.md`](./component-diagram.md) | Sơ đồ thành phần tổng thể, cấu trúc Frontend (`5 pages`, `6 components`, `context/hooks/api`) và Backend (`routers`, `services`, `models`) | Đã hoàn thành |
| 6 | **Deployment Diagram** | [`docs/component-diagram.md`](./component-diagram.md) | Sơ đồ triển khai 3 container Docker (`frontend` Nginx, `backend` FastAPI, `db` PostgreSQL + volume `db_data`) theo [`compose.yaml`](../compose.yaml) | Đã hoàn thành |

---

## 3. Ánh xạ nguồn để đối chiếu khi vẽ và review sơ đồ

| Loại sơ đồ | Nguồn đối chiếu trực tiếp trong repository |
| --- | --- |
| Use Case & Edge Cases | [`AGENTS.md`](../AGENTS.md) (mục 4 và mục 5), [`frontend/app/src/App.tsx`](../frontend/app/src/App.tsx) |
| Dữ liệu & Class/Entity | [`backend/app/models/`](../backend/app/models/), [`backend/app/schemas/__init__.py`](../backend/app/schemas/__init__.py), [`docs/backend-design.md`](./backend-design.md) |
| Luồng xử lý & Tương tác | [`backend/app/routers/`](../backend/app/routers/), [`backend/app/services/`](../backend/app/services/), [`docs/api-reference.md`](./api-reference.md) |
| Thành phần & Triển khai | [`compose.yaml`](../compose.yaml), [`backend/Dockerfile`](../backend/Dockerfile), [`frontend/app/Dockerfile`](../frontend/app/Dockerfile), [`frontend/app/nginx.conf`](../frontend/app/nginx.conf) |
