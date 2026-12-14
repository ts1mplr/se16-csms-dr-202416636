# Database ERD — Hệ thống Quản lý Trạm Sạc Xe Điện (CSMS)

Tài liệu này mô tả **Sơ đồ quan hệ thực thể (Entity Relationship Diagram — ERD)** ở mức vật lý của hệ thống **CSMS**, khớp 100% với 6 bảng, các cột, khóa chính/ngoại, ràng buộc và quan hệ đã đặc tả trong [database-design.md](./database-design.md).

---

## 1. Sơ đồ ERD (Mermaid `erDiagram`)

```mermaid
erDiagram
    users ||--o{ reservations : "dat_truoc (1-N)"
    users |o--o{ sessions : "sac_xe (0..1-N)"
    users |o--o{ payment : "thanh_toan (0..1-N)"
    stations ||--o{ chargers : "so_huu (1-N, CASCADE)"
    chargers ||--o{ reservations : "duoc_dat (1-N)"
    chargers ||--o{ sessions : "thuc_hien (1-N)"
    sessions ||--o| payment : "doi_soat (1-0..1, UNIQUE)"

    users {
        BIGSERIAL id PK "NOT NULL"
        VARCHAR username UK "VARCHAR(100) NOT NULL UNIQUE"
        VARCHAR password_hash "VARCHAR(255) NOT NULL (Argon2)"
        BOOLEAN is_admin "NOT NULL DEFAULT false"
        NUMERIC balance "NUMERIC(12,0) NOT NULL DEFAULT 0, CHECK TRUNC"
    }

    stations {
        BIGSERIAL id PK "NOT NULL"
        VARCHAR address "VARCHAR(255) NOT NULL"
        NUMERIC lat "NUMERIC(9,6) NOT NULL (IDX)"
        NUMERIC lon "NUMERIC(9,6) NOT NULL (IDX)"
        NUMERIC price_per_hour "NUMERIC(10,2) NOT NULL (VND/h)"
    }

    chargers {
        BIGSERIAL id PK "NOT NULL"
        BIGINT station_id FK "NOT NULL -> stations.id ON DELETE CASCADE"
        VARCHAR code "VARCHAR(50) NOT NULL, UNIQUE(station_id, code)"
        VARCHAR status "VARCHAR(20) NOT NULL DEFAULT available"
    }

    reservations {
        BIGSERIAL id PK "NOT NULL"
        BIGINT user_id FK "NOT NULL -> users.id"
        BIGINT charger_id FK "NOT NULL -> chargers.id (IDX)"
        TIMESTAMPTZ start_time "NOT NULL (UTC, IDX)"
        TIMESTAMPTZ end_time "NOT NULL (UTC)"
        NUMERIC deposit_amount "NUMERIC(12,2) NOT NULL DEFAULT 0.00"
        NUMERIC refund_amount "NUMERIC(12,2) NOT NULL DEFAULT 0.00"
        VARCHAR status "VARCHAR(20) NOT NULL DEFAULT booked (IDX)"
    }

    sessions {
        BIGSERIAL id PK "NOT NULL"
        BIGINT user_id FK "NULL -> users.id (NULL = guest)"
        BIGINT charger_id FK "NOT NULL -> chargers.id (IDX)"
        TIMESTAMPTZ start_time "NOT NULL (UTC)"
        TIMESTAMPTZ end_time "NULL (UTC)"
        NUMERIC total_amount "NUMERIC(12,2) NOT NULL DEFAULT 0.00"
        VARCHAR status "VARCHAR(20) NOT NULL DEFAULT charging (IDX)"
    }

    payment {
        BIGSERIAL id PK "NOT NULL"
        BIGINT session_id FK "NOT NULL UNIQUE -> sessions.id"
        BIGINT user_id FK "NULL -> users.id (NULL = guest)"
        NUMERIC amount "NUMERIC(12,2) NOT NULL (VND)"
        TIMESTAMPTZ paid_at "NULL (UTC)"
    }
```

---

## 2. Chi tiết các mối quan hệ & Bản số (Cardinality)

| Quan hệ | Loại | Khóa liên kết | Quy tắc nghiệp vụ & Toàn vẹn |
| --- | --- | --- | --- |
| `stations` → `chargers` | **1 : N** (bắt buộc ở phía `chargers`) | `chargers.station_id` → `stations.id` | Một trạm có 0 hoặc nhiều trụ sạc; mỗi trụ thuộc đúng 1 trạm. FK có `ON DELETE CASCADE`, nhưng API Admin chặn xóa trạm/trụ nếu đã có dữ liệu trong `reservations` hoặc `sessions`. Mã trụ `code` duy nhất trong phạm vi `station_id` (`uq_charger_station_code`). |
| `users` → `reservations` | **1 : N** (bắt buộc ở phía `reservations`) | `reservations.user_id` → `users.id` | Chỉ người dùng đã đăng nhập (`User App`) mới có thể đặt trước khung giờ. Một user có thể có 0 hoặc nhiều lịch đặt. |
| `chargers` → `reservations` | **1 : N** (bắt buộc ở phía `reservations`) | `reservations.charger_id` → `chargers.id` | Một trụ có thể nhận nhiều lịch đặt miễn là các bản ghi có `status = 'booked'` không giao nhau trên `[start_time, end_time)`. |
| `users` → `sessions` | **0..1 : N** (tùy chọn ở phía `users`) | `sessions.user_id` → `users.id` | `user_id NOT NULL` đối với thành viên (`User App`); `user_id IS NULL` đối với **khách vãng lai** (xác thực qua HMAC `guest_token`). |
| `chargers` → `sessions` | **1 : N** (bắt buộc ở phía `sessions`) | `sessions.charger_id` → `chargers.id` | Một trụ có nhiều phiên sạc trong lịch sử, nhưng tại một thời điểm chỉ tối đa **1 phiên** có `status = 'charging'` (được bảo vệ bằng `SELECT ... FOR UPDATE` trên `chargers`). |
| `sessions` → `payment` | **1 : 0..1** (quan hệ **1 : 1**) | `payment.session_id` → `sessions.id` (`UNIQUE`) | Mỗi phiên sạc chỉ tạo tối đa 1 bản ghi `payment` khi kết thúc (`status = 'completed'`), bảo đảm tính duy nhất ở mức DB bằng ràng buộc `UNIQUE(session_id)`. |
| `users` → `payment` | **0..1 : N** (tùy chọn ở phía `users`) | `payment.user_id` → `users.id` | Lưu người trả tiền tương ứng với `sessions.user_id`; `NULL` nếu là giao dịch của khách vãng lai thanh toán sau khi kết thúc phiên. |

---

## 3. Lưu ý về quan hệ logic `reservations` ↔ `sessions`

Theo thiết kế tối giản 6 bảng trong [AGENTS.md](../AGENTS.md), bảng `sessions` **không chứa cột khóa ngoại `reservation_id`**. Thay vào đó, mối liên kết giữa phiên sạc và lượt đặt trước được suy luận động ở tầng service ([reservations.py](../backend/app/db/queries/reservations.py) — hàm `find_for_session`, gọi qua `session_service.find_own_reservation`) theo các điều kiện:

1. `sessions.user_id IS NOT NULL` (không áp dụng cho khách vãng lai).
2. `reservations.charger_id = sessions.charger_id` và `reservations.user_id = sessions.user_id`.
3. `reservations.status = 'booked'`.
4. Khớp khung giờ chứa `sessions.start_time` (`start_time <= session.start_time < end_time`), hoặc lượt đặt gần nhất sắp tới cùng chủ sở hữu nếu bắt đầu sạc sớm hơn khung giờ đặt.

Khi chốt phiên (`settle_session`), hệ thống sử dụng bản ghi `Reservation` tìm được để đối soát `deposit_amount`, tính `refund_amount` (nếu kết thúc sớm) hoặc trừ thêm `extra_amount` (nếu sạc quá giờ), rồi chuyển `reservations.status = 'closed'`.
