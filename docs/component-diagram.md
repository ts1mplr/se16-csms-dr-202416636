# Component Diagram — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện — Giả lập)

> Tài liệu mô tả kiến trúc thành phần (Component Diagram) và triển khai (Deployment Diagram) của hệ thống CSMS, kèm các biểu đồ tuần tự (Sequence Diagram) cho những luồng nghiệp vụ phức tạp nhất.
>
> **Nguồn:** toàn bộ sơ đồ được dựng trực tiếp từ **mã nguồn thật** trong repo (`backend/app/`, `frontend/app/src/`, `compose.yaml`), không phải từ đặc tả lý thuyết.

---

## 1. Sơ đồ tổng quan kiến trúc (Component Diagram)

Hệ thống theo kiến trúc **phân tầng (layered architecture)**: Frontend SPA → Reverse Proxy → Backend API → Service → Model → Database.

```mermaid
graph TB
    subgraph Client["🖥️ Trình duyệt người dùng"]
        direction TB
        UI["React SPA<br/>(TypeScript + Vite)"]
        LEAFLET["Leaflet.js<br/>Bản đồ OpenStreetMap"]
        UI --> LEAFLET
    end

    subgraph Frontend["📦 Container frontend (Nginx :80 → :5173)"]
        direction TB
        NGINX["Nginx<br/>Reverse Proxy"]
        STATIC["Static Assets<br/>(dist/ sau vite build)"]
        NGINX --> STATIC
    end

    subgraph Backend["🐍 Container backend (FastAPI :8000)"]
        direction TB
        ROUTERS["Routers Layer<br/>auth · wallet · stations<br/>reservations · sessions · admin"]
        DEPS["Dependency Layer<br/>get_optional_user · get_current_user<br/>get_current_admin"]
        SERVICES["Service Layer<br/>reservation_service · session_service<br/>charger_service · station_service<br/>pricing · refund"]
        TICKER["Ticker (background task)<br/>auto_stop_for_next_reservation<br/>auto_stop_expired_sessions<br/>forfeit_no_show"]
        MODELS["Model Layer (SQLAlchemy)<br/>User · Station · Charger<br/>Reservation · ChargingSession · Payment"]
        SECURITY["Security<br/>Argon2 · JWT · HMAC guest token"]

        ROUTERS --> DEPS
        DEPS --> SECURITY
        ROUTERS --> SERVICES
        SERVICES --> SECURITY
        SERVICES --> MODELS
        TICKER --> SERVICES
        TICKER --> MODELS
    end

    subgraph DB["🗄️ Container db (PostgreSQL :5432)"]
        PG[("PostgreSQL<br/>6 bảng + 3 index")]
    end

    UI -- "HTTP /api/*<br/>JSON" --> NGINX
    STATIC -. "SPA fallback" .-> UI
    NGINX -- "proxy_pass<br/>(nội bộ Docker network)" --> ROUTERS
    MODELS -- "asyncpg<br/>async SQL" --> PG
    TICKER -. "mỗi 5 giây<br/>(TICK_INTERVAL_SECONDS)" .-> PG

    classDef client fill:#e1f5ff,stroke:#0288d1,stroke-width:2px
    classDef proxy fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    classDef app fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px
    classDef data fill:#e8f5e9,stroke:#388e3c,stroke-width:2px

    class UI,LEAFLET client
    class NGINX,STATIC proxy
    class ROUTERS,DEPS,SERVICES,TICKER,MODELS,SECURITY app
    class PG data
```

### 1.1 Giải thích thành phần

| Thành phần | Trách nhiệm | Tệp nguồn |
| --- | --- | --- |
| **React SPA** | Giao diện người dùng: bản đồ, đặt chỗ, sạc, quản trị | `frontend/app/src/` |
| **Leaflet.js** | Hiển thị 14 trạm sạc theo toạ độ `lat`/`lon` | `frontend/app/src/components/StationMap.tsx` |
| **Nginx** | Phục vụ static build + proxy `/api/` tới backend, SPA fallback | `frontend/nginx.conf` |
| **Routers** | Định nghĩa endpoint HTTP, validate request/response bằng Pydantic | `backend/app/routers/` |
| **Dependency Layer** | Xác thực JWT, phân biệt ẩn danh / user / admin | `backend/app/deps.py` |
| **Service Layer** | Toàn bộ logic nghiệp vụ: đặt chỗ, phiên sạc, tính tiền, đối soát cọc | `backend/app/services/` |
| **Ticker** | Tác vụ nền tự động xử lý các mốc thời gian | `backend/app/services/ticker.py` |
| **Model Layer** | Ánh xạ ORM tới 6 bảng PostgreSQL | `backend/app/models/` |
| **Security** | Hash Argon2, phát hành/giải mã JWT, HMAC guest token | `backend/app/security.py` |
| **PostgreSQL** | Lưu trữ bền vững, hỗ trợ `SELECT ... FOR UPDATE` | `compose.yaml` (image `postgres:18-alpine`) |

---

## 2. Sơ đồ thành phần Frontend (chi tiết)

```mermaid
graph LR
    subgraph Pages["Pages (5)"]
        P1["MapPage<br/>(màn hình mặc định)"]
        P2["LoginPage"]
        P3["RegisterPage"]
        P4["ProfilePage"]
        P5["AdminPage"]
    end

    subgraph Components["Components (6)"]
        C1["StationMap"]
        C2["ChargerCard"]
        C3["ReservationDialog"]
        C4["TopUpDialog"]
        C5["Navbar"]
        C6["StatusBadge"]
    end

    subgraph Context["Context & Hooks"]
        X1["AuthContext<br/>(lưu JWT, user)"]
        X2["usePolling<br/>(realtime 5s)"]
    end

    subgraph Lib["Lib & API"]
        L1["api/client.ts<br/>(fetch wrapper)"]
        L2["api/types.ts"]
        L3["lib/format.ts<br/>(VND, thời gian)"]
        L4["lib/activeSession.ts"]
    end

    P1 --> C1
    P1 --> C2
    P1 --> C3
    P1 --> C4
    P2 --> X1
    P3 --> X1
    P4 --> X2
    P4 --> L3
    P5 --> X2
    C1 --> C6
    C2 --> C6
    C5 --> X1

    P1 --> L1
    P2 --> L1
    P3 --> L1
    P4 --> L1
    P5 --> L1
    C3 --> L1
    C4 --> L1
    L1 --> L2
    P4 --> L4
```

---

## 3. Sơ đồ triển khai (Deployment Diagram)

Dựng đúng theo [`compose.yaml`](../compose.yaml) — 3 service chạy chung một Docker network.

```mermaid
graph TB
    subgraph Host["🖥️ Máy host (Docker Compose)"]
        subgraph Net["Docker network: csms_default"]

            subgraph FE["service: frontend"]
                FE1["image: csms-frontend<br/>(nginx:alpine)<br/>port 80 → host 5173"]
            end

            subgraph BE["service: backend"]
                BE1["image: csms-backend<br/>(python:3.12-slim)<br/>port 8000 → host 8000<br/>CMD: fastapi run app/main.py"]
            end

            subgraph DBC["service: db"]
                DB1["image: postgres:18-alpine<br/>port 5432 (nội bộ)<br/>healthcheck: pg_isready"]
                VOL[("volume: db_data<br/>/var/lib/postgresql")]
                DB1 --- VOL
            end
        end
    end

    USER["👤 Người dùng (public)<br/>https://csms.anhduclee.io.vn"] -- "HTTPS :443 → :80" --> FE1
    LOCAL["👤 Người dùng (cục bộ)"] -- "http://localhost:5173" --> FE1
    DEV["👤 Dev / Swagger"] -- "https://csms.anhduclee.io.vn/docs<br/>http://localhost:8000/docs" --> BE1
    FE1 -- "proxy_pass http://backend:8000" --> BE1
    BE1 -- "DATABASE_URL<br/>postgresql+asyncpg://...@db:5432/csms" --> DB1
    BE -- "depends_on:<br/>condition: service_healthy" --> DB

    style FE1 fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style BE1 fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px
    style DB1 fill:#e8f5e9,stroke:#388e3c,stroke-width:2px
    style VOL fill:#e8f5e9,stroke:#388e3c
```

### 3.1 Bảng hạ tầng & cổng mạng

| Service | Image / Base | Cổng nội bộ | Cổng host | Phụ thuộc | Healthcheck |
| --- | --- | --- | --- | --- | --- |
| `db` | `postgres:18-alpine` | `5432` | *(không public)* | — | `pg_isready -U $POSTGRES_USER -d $POSTGRES_DB`, 5s/lần, 12 lần thử |
| `backend` | `python:3.12-slim` | `8000` | `8000` | `db` (`service_healthy`) | — |
| `frontend` | `node:22-alpine` build → `nginx:alpine` | `80` | `5173` | `backend` | — |

> **Lưu ý:** service `db` **không** map cổng ra host, nên PostgreSQL chỉ truy cập được trong Docker network — đây là ranh giới bảo mật tốt cho môi trường demo.

### 3.2 Ranh giới tin cậy (Trust boundaries)

1. **Trình duyệt ⇄ Nginx:** công khai; mọi thứ đi qua HTTPS của tầng host (nếu có).
2. **Nginx ⇄ Backend:** nội bộ Docker network; không lộ trực tiếp (trừ khi mở cổng `8000` để xem Swagger).
3. **Backend ⇄ PostgreSQL:** nội bộ, xác thực bằng `POSTGRES_USER` / `POSTGRES_PASSWORD` từ `.env`.
4. **Bí mật:** `JWT_SECRET` dùng chung cho cả JWT và `guest_token` HMAC — đọc từ biến môi trường, **không** hard-code trong mã nguồn.

---

## 4. Sequence Diagram — UC-05: Bắt đầu phiên sạc

Là luồng rẽ nhánh nhiều nhất trong hệ thống: user app / khách vãng lai / đang trong khung giờ giữ chỗ, và là nơi xảy ra tranh chấp đồng thời (EB-07).

```mermaid
sequenceDiagram
    autonumber
    actor U as Người dùng<br/>(User hoặc Khách)
    participant API as POST /api/sessions/start
    participant DEP as deps.get_optional_user
    participant SVC as session_service.start_session
    participant DB as PostgreSQL

    U->>API: { charger_id } (+ Bearer token nếu đã đăng nhập)
    API->>DEP: Xác thực tuỳ chọn
    alt Có Bearer token hợp lệ
        DEP-->>API: User đã đăng nhập
    else Không có / token sai
        DEP-->>API: None (khách vãng lai)
    end

    API->>SVC: start_session(charger_id, user)
    SVC->>DB: SELECT charger FOR UPDATE
    Note over SVC,DB: 🔒 Khoá bi quan chống race condition (EB-07)

    alt Trụ không tồn tại
        SVC-->>U: 404 Không tìm thấy trụ sạc
    else charger.status == 'offline'
        SVC-->>U: 409 Trụ đang bảo trì
    else Đã có phiên charging
        SVC-->>U: 409 Trụ đang có phiên sạc khác
    end

    SVC->>DB: Lấy price_per_hour của trạm
    SVC->>DB: Tìm reservation đang trong khung [start, end)

    alt Đang trong khung giờ của người khác
        Note over SVC: Trụ bị giữ cho chủ reservation
        alt user == chủ reservation
            Note over SVC: ✅ Cho phép bắt đầu
        else user khác hoặc khách vãng lai
            SVC-->>U: 409 Trụ đang trong khung giờ đặt trước của người khác
        end
    else Không bị giữ chỗ (đang available)
        alt Khách vãng lai (user == None)
            SVC->>DB: Tìm lượt đặt booked gần nhất (start_time > now)
            alt Còn < 15 phút tới lượt đặt
                SVC-->>U: 409 Trụ sắp được giữ chỗ (EB-01)
            else Không có lượt đặt hoặc còn >= 15 phút
                Note over SVC: ✅ Cho phép bắt đầu
            end
        else User app
            SVC->>DB: User có lịch đặt trên trụ này?
            alt Không có lịch và balance < giá 1 giờ
                SVC-->>U: 402 Số dư không đủ cho 1 giờ sạc
            else Đủ điều kiện
                Note over SVC: ✅ Cho phép bắt đầu
            end
        end
    end

    SVC->>DB: INSERT session (status='charging')
    SVC->>DB: UPDATE charger SET status='charging'
    SVC->>DB: COMMIT

    opt Khách vãng lai
        Note over SVC: Cấp guest_token = HMAC-SHA256(session_id + start_time)
        Note over SVC: Stateless — không lưu DB
    end

    SVC-->>API: session + guest_token
    API-->>U: 201 { session, guest_token }
```

---

## 5. Sequence Diagram — UC-06 (EB-05): Kết thúc sớm trong khung giờ đặt

```mermaid
sequenceDiagram
    autonumber
    actor U as User (chủ lịch đặt)
    participant API as POST /api/sessions/{id}/stop
    participant SVC as session_service.stop_session
    participant SET as settle_session
    participant DB as PostgreSQL

    U->>API: Yêu cầu kết thúc (+ Bearer token)
    API->>SVC: stop_session(session_id, user)
    SVC->>DB: SELECT charger FOR UPDATE
    Note over SVC,DB: 🔒 Thứ tự khoá: charger → session
    SVC->>DB: SELECT session FOR UPDATE

    alt Phiên không tồn tại
        SVC-->>U: 404 Không tìm thấy phiên sạc
    else Phiên đã kết thúc
        SVC-->>U: 409 Phiên sạc này đã kết thúc
    else Không phải chủ phiên
        SVC-->>U: 403 Bạn không phải người đang sạc
    end

    SVC->>SET: settle_session(charger, session, now)
    SET->>DB: Lấy price_per_hour
    Note over SET: total = ROUND((now − start)/3600 × price, 2)
    SET->>DB: Tìm reservation gắn với phiên

    alt Có reservation và now < res.end_time (kết thúc sớm — EB-05)
        Note over SET: actual_paid = MIN(total, deposit)
        Note over SET: refund = deposit − actual_paid
        SET->>DB: UPDATE user SET balance = balance + refund
        SET->>DB: reservation.refund_amount = refund, status='closed'
        Note over SET: 💡 Chỉ ghi payment = actual_paid
    else Sạc quá giờ (now >= res.end_time — EB-06)
        Note over SET: extra = MAX(0, total − deposit)
        SET->>DB: UPDATE user SET balance = balance − extra
        SET->>DB: reservation.refund_amount = 0, status='closed'
    else Không có reservation
        SET->>DB: UPDATE user SET balance = balance − total
    end

    SET->>DB: session.status='completed', total_amount=total, end_time=now
    SET->>DB: INSERT payment
    SET->>DB: UPDATE charger SET status='available'
    Note over SET: ⚡ Mở trụ NGAY để người khác vào sạc
    SET->>DB: COMMIT

    SET-->>U: 200 { session đã chốt, payment }
```

---

## 6. Sequence Diagram — UC-07 (EB-02, EB-06): Ticker tự ngắt phiên

```mermaid
sequenceDiagram
    autonumber
    participant TK as Ticker loop<br/>(mỗi 5 giây)
    participant SVC as auto_stop_for_next_reservation
    participant SET as settle_session
    participant DB as PostgreSQL
    participant U2 as Chủ lượt đặt kế tiếp

    loop Mỗi TICK_INTERVAL_SECONDS (5s)
        TK->>SVC: Chạy chu kỳ với now = NOW()
        SVC->>DB: SELECT mọi session status='charging'

        loop Từng phiên đang sạc
            SVC->>DB: SELECT charger FOR UPDATE
            SVC->>DB: SELECT session FOR UPDATE
            SVC->>DB: Tìm reservation booked<br/>start_time <= now<br/>AND start_time > session.start_time<br/>AND user_id != người đang sạc

            alt Không có lượt đặt kế tiếp
                Note over SVC: Phiên tiếp tục sạc bình thường
            else Đã chạm mốc next_res.start_time (EB-02)
                Note over SET: ended_at = MAX(next_res.start_time, session.start_time)
                Note over SET: total = ROUND((ended_at − start)/3600 × price, 2)
                SVC->>SET: settle_session(..., ended_at)
                SET->>DB: Chốt phiên tại ĐÚNG mốc ngắt
                SET->>DB: Đóng reservation + ghi payment
                SET->>DB: charger.status = 'available'
                Note over U2: ✅ Trụ sẵn sàng cho chủ lượt đặt kế tiếp
            end
        end

        Note over TK: Chu kỳ cũng xử lý:<br/>• auto_stop_expired_sessions (phiên > 2 giờ)<br/>• forfeit_no_show (EB-03)<br/>• reconcile_all (đồng bộ trạng thái trụ)
        TK->>DB: COMMIT
    end
```

> **Điểm mấu chốt của UC-07/UC-08:** phiên **không** bị ngắt tại `res.end_time` của chính nó, cũng không bị ngắt 15 phút trước lượt sau. Nó chỉ bị ngắt khi **chạm đúng** `start_time` của lượt đặt kế tiếp (điều kiện `Reservation.start_time <= now` trong ticker). Điều này cho phép sạc quá giờ (EB-06) nhưng vẫn đảm bảo nhường trụ đúng hẹn.

---

## 7. Sequence Diagram — UC-09 (EB-08): Admin chuyển trụ sang `offline`

```mermaid
sequenceDiagram
    autonumber
    actor A as Admin
    participant API as POST /api/admin/chargers/{id}/status
    participant DEP as get_current_admin
    participant CS as charger_service.set_offline
    participant SET as settle_session
    participant DB as PostgreSQL

    A->>API: { status: "offline" } + Bearer admin
    API->>DEP: Kiểm tra is_admin
    alt Không phải admin
        DEP-->>A: 403 Chỉ quản trị viên
    end

    API->>CS: set_offline(charger_id)
    Note over CS: 🔐 Toàn bộ xử lý trong MỘT transaction
    CS->>DB: SELECT charger FOR UPDATE

    alt Trụ không tồn tại
        CS-->>A: 404
    else Đã offline
        CS-->>A: 200 (không làm gì)
    end

    CS->>DB: SELECT session đang 'charging' FOR UPDATE

    alt Có phiên đang chạy
        CS->>SET: settle_session(..., free_of_charge=True)
        alt User app
            Note over SET: Hoàn 100% cọc còn hiệu lực
            SET->>DB: UPDATE user SET balance += deposit
        else Khách vãng lai
            Note over SET: total_amount = 0, payment.amount = 0<br/>Không thu phí
        end
        SET->>DB: session.status='completed'
    end

    CS->>DB: SELECT mọi reservation 'booked' FOR UPDATE
    loop Từng lượt đặt bị ảnh hưởng
        Note over CS: Hoàn 100% cọc
        CS->>DB: UPDATE user SET balance += deposit_amount
        CS->>DB: refund_amount = deposit, status='closed'
    end

    CS->>DB: UPDATE charger SET status='offline'
    CS->>DB: COMMIT

    CS-->>A: 200 { charger, stopped_sessions, refunded_reservations }
    Note over A: Từ nay không ai đặt chỗ<br/>hoặc bắt đầu sạc trên trụ này
```

---

## 8. Bảng truy vết Component ↔ Use Case ↔ Tệp nguồn

| Component | Use Case | Tệp nguồn |
| --- | --- | --- |
| `routers/auth.py` | UC-01 | `backend/app/routers/auth.py` |
| `routers/wallet.py` | UC-01 | `backend/app/routers/wallet.py` |
| `routers/stations.py` | UC-02 | `backend/app/routers/stations.py` |
| `services/reservation_service.py` | UC-03, UC-04 | `backend/app/services/reservation_service.py` |
| `services/session_service.py` | UC-05, UC-06, UC-08 | `backend/app/services/session_service.py` |
| `services/ticker.py` | UC-07, EB-02, EB-03, EB-06 | `backend/app/services/ticker.py` |
| `services/charger_service.py` | UC-09, EB-08 | `backend/app/services/charger_service.py` |
| `db/queries/reservations.py` | UC-05, UC-06 | `backend/app/db/queries/reservations.py` |
| `services/pricing.py` | Tất cả (công thức tiền) | `backend/app/services/pricing.py` |
| `security.py` | UC-01, UC-05 | `backend/app/security.py` |
| `deps.py` | Phân quyền toàn hệ thống | `backend/app/deps.py` |
| `models/*.py` | Schema 6 bảng | `backend/app/models/` |
| `components/StationMap.tsx` | UC-02 | `frontend/app/src/components/StationMap.tsx` |
| `pages/AdminPage.tsx` | UC-09 | `frontend/app/src/pages/AdminPage.tsx` |

---

## 9. Nguyên tắc thiết kế rút ra từ kiến trúc

1. **Tách bạch tầng (separation of concerns):** Router chỉ lo HTTP; mọi quy tắc nghiệp vụ nằm ở Service. Nhờ vậy Service hoàn toàn tái sử dụng được cho cả API lẫn ticker.
2. **Một nguồn sự thật cho công thức tiền:** `pricing.py` là nơi duy nhất tính `ROUND(hours × price, 2)`, dùng chung cho đặt cọc, huỷ lịch và chốt phiên — tránh lệch số giữa các luồng.
3. **Nhất quán khoá:** mọi transaction có đụng tới trụ đều khoá theo thứ tự `charger → session`, loại bỏ khả năng deadlock giữa ticker và request người dùng.
4. **Ticker là "đồng hồ" của hệ thống:** mọi mốc thời gian phức tạp (ngắt phiên, thu cọc no-show, hết hạn 2 giờ) được đẩy về một chỗ, giúp controller mỏng và dễ kiểm thử.
5. **Không trạng thái ở phía server cho khách vãng lai:** `guest_token` là HMAC tính từ `session_id` + `start_time`, nên backend không cần lưu token và vẫn chống được việc kết thúc phiên của người khác.
