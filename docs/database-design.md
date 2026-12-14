# Thiết kế Cơ sở dữ liệu — Hệ thống Quản lý Trạm Sạc Xe Điện (CSMS)

Tài liệu này mô tả chi tiết thiết kế cơ sở dữ liệu quan hệ của hệ thống **CSMS (Charging Station Management System)**, đối chiếu trực tiếp giữa đặc tả trong [AGENTS.md](../AGENTS.md) và mã nguồn SQLAlchemy ORM hiện tại trong [backend/app/models/](../backend/app/models/__init__.py).

---

## 1. Tổng quan kiến trúc dữ liệu

| Thuộc tính | Giá trị / Quy ước |
| --- | --- |
| **Hệ quản trị CSDL** | PostgreSQL (`postgres:18-alpine` theo [compose.yaml](../compose.yaml)) |
| **ORM & Driver** | SQLAlchemy 2.x (`asyncio`) + `asyncpg` ([db/session.py](../backend/app/db/session.py)) |
| **Số lượng bảng** | 6 bảng tối giản: `users`, `stations`, `chargers`, `reservations`, `sessions`, `payment` |
| **Khóa chính (PK)** | `BIGINT` / `BIGSERIAL` tự tăng (`autoincrement=True`) |
| **Thời gian** | `TIMESTAMPTZ` (`DateTime(timezone=True)`), chuẩn hoá về UTC ở tầng service |
| **Tiền tệ** | **VND** (không sử dụng đơn vị điện năng `kWh`), tính trực tiếp theo `thời lượng (giờ) × price_per_hour` |
| **Kiểm soát đồng thời** | Khóa bi quan ở mức dòng bằng `SELECT ... FOR UPDATE` trong transaction |

---

## 2. Danh sách bảng & Tóm tắt vai trò

| STT | Tên bảng | Model SQLAlchemy | Vai trò chính |
| --- | --- | --- | --- |
| 1 | `users` | `User` | Lưu tài khoản người dùng, quản trị viên, thông tin đăng nhập (Argon2) và số dư ví giả lập (VND). |
| 2 | `stations` | `Station` | Lưu thông tin trạm sạc: địa chỉ, tọa độ bản đồ Leaflet (`lat`, `lon`) và đơn giá theo giờ. |
| 3 | `chargers` | `Charger` | Lưu các trụ sạc thuộc từng trạm, mã định danh trụ và trạng thái vận hành (`available`, `charging`, `offline`). |
| 4 | `reservations` | `Reservation` | Lưu lịch đặt trước khung giờ của User, tiền cọc (`deposit_amount`), tiền hoàn (`refund_amount`) và trạng thái. |
| 5 | `sessions` | `ChargingSession` | Lưu phiên sạc thực tế của User hoặc Khách vãng lai (`user_id IS NULL`), thời gian bắt đầu/kết thúc và tổng tiền. |
| 6 | `payment` | `Payment` | Lưu chứng từ thanh toán gắn **1–1** với mỗi phiên sạc (`session_id UNIQUE`). |

---

## 3. Đặc tả chi tiết từng bảng

### 3.1. Bảng `users`
Lưu trữ thông tin tài khoản người dùng (`is_admin = false`) và quản trị viên (`is_admin = true`), kèm số dư ví giả lập.

| Cột | Kiểu dữ liệu (PostgreSQL) | Nullable | Mặc định | Ràng buộc | Mô tả |
| --- | --- | --- | --- | --- | --- |
| `id` | `BIGSERIAL` (`BIGINT`) | `NOT NULL` | Auto-increment | `PRIMARY KEY` | Mã định danh duy nhất của tài khoản |
| `username` | `VARCHAR(100)` | `NOT NULL` | — | `UNIQUE` | Tên đăng nhập duy nhất |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` | — | — | Mật khẩu đã băm bằng Argon2 (`pwdlib[argon2]`) |
| `is_admin` | `BOOLEAN` | `NOT NULL` | `FALSE` | — | Phân quyền quản trị (`true` = Admin, `false` = User thường) |
| `balance` | `NUMERIC(12, 0)` | `NOT NULL` | `0` | `CHECK (balance = TRUNC(balance))` | Số dư ví giả lập (đơn vị: số nguyên VND) |

* **Ràng buộc & Chỉ mục:**
  * `PRIMARY KEY (id)`
  * `UNIQUE (username)` (tự động tạo B-Tree unique index)
  * `CONSTRAINT ck_users_balance_integer CHECK (balance = TRUNC(balance))`
* **Ghi chú:** Kiểm tra số dư đủ trước khi đặt cọc/sạc được thực hiện ở tầng service bằng khóa `SELECT ... FOR UPDATE` trên dòng `users`.

---

### 3.2. Bảng `stations`
Lưu trữ thông tin các trạm sạc hiển thị trên bản đồ Leaflet.

| Cột | Kiểu dữ liệu (PostgreSQL) | Nullable | Mặc định | Ràng buộc | Mô tả |
| --- | --- | --- | --- | --- | --- |
| `id` | `BIGSERIAL` (`BIGINT`) | `NOT NULL` | Auto-increment | `PRIMARY KEY` | Mã định danh duy nhất của trạm sạc |
| `address` | `VARCHAR(255)` | `NOT NULL` | — | — | Địa chỉ / tên hiển thị của trạm (tìm kiếm hỗ trợ tiếng Việt không dấu ở API) |
| `lat` | `NUMERIC(9, 6)` | `NOT NULL` | — | — | Vĩ độ (`-90` đến `90`), độ chính xác 6 chữ số thập phân |
| `lon` | `NUMERIC(9, 6)` | `NOT NULL` | — | — | Kinh độ (`-180` đến `180`), độ chính xác 6 chữ số thập phân |
| `price_per_hour` | `NUMERIC(10, 2)` | `NOT NULL` | — | — | Đơn giá sạc theo giờ (VND/giờ) |

* **Ràng buộc & Chỉ mục:**
  * `PRIMARY KEY (id)`
  * `INDEX idx_stations_coords ON stations (lat, lon)` — hỗ trợ truy vấn/sắp xếp theo tọa độ địa lý.

---

### 3.3. Bảng `chargers`
Lưu trữ danh sách trụ sạc thuộc từng trạm.

| Cột | Kiểu dữ liệu (PostgreSQL) | Nullable | Mặc định | Ràng buộc | Mô tả |
| --- | --- | --- | --- | --- | --- |
| `id` | `BIGSERIAL` (`BIGINT`) | `NOT NULL` | Auto-increment | `PRIMARY KEY` | Mã định danh duy nhất của trụ sạc |
| `station_id` | `BIGINT` | `NOT NULL` | — | `FK -> stations(id) ON DELETE CASCADE` | Khóa ngoại trỏ tới trạm chứa trụ |
| `code` | `VARCHAR(50)` | `NOT NULL` | — | `UNIQUE (station_id, code)` | Mã trụ trong phạm vi trạm (VD: `HT-01`, `LC-04`) |
| `status` | `VARCHAR(20)` | `NOT NULL` | `'available'` | — | Trạng thái trụ: `'available'` \| `'charging'` \| `'offline'` |

* **Ràng buộc & Chỉ mục:**
  * `PRIMARY KEY (id)`
  * `FOREIGN KEY (station_id) REFERENCES stations(id) ON DELETE CASCADE`
  * `CONSTRAINT uq_charger_station_code UNIQUE (station_id, code)` — không cho phép trùng mã trụ trong cùng một trạm.
* **Quy tắc xóa:** Dù khóa ngoại dùng `ON DELETE CASCADE`, router Admin chặn xóa trạm/trụ (`HTTP 409`) nếu bất kỳ trụ nào đã phát sinh dữ liệu trong `sessions` hoặc `reservations`.

---

### 3.4. Bảng `reservations`
Lưu trữ các lượt đặt trước khung giờ sạc của người dùng đã đăng nhập (`User App`). Khách vãng lai không thể tạo bản ghi trong bảng này.

| Cột | Kiểu dữ liệu (PostgreSQL) | Nullable | Mặc định | Ràng buộc | Mô tả |
| --- | --- | --- | --- | --- | --- |
| `id` | `BIGSERIAL` (`BIGINT`) | `NOT NULL` | Auto-increment | `PRIMARY KEY` | Mã định danh duy nhất của lượt đặt trước |
| `user_id` | `BIGINT` | `NOT NULL` | — | `FK -> users(id)` | Người dùng đặt chỗ |
| `charger_id` | `BIGINT` | `NOT NULL` | — | `FK -> chargers(id)` | Trụ sạc được đặt trước |
| `start_time` | `TIMESTAMPTZ` | `NOT NULL` | — | — | Thời điểm bắt đầu giữ chỗ (UTC) |
| `end_time` | `TIMESTAMPTZ` | `NOT NULL` | — | — | Thời điểm kết thúc khung giờ giữ chỗ (UTC) |
| `deposit_amount` | `NUMERIC(12, 2)` | `NOT NULL` | `0.00` | — | Tiền cọc đã trừ từ ví khi tạo lịch (`ROUND(hours * price_per_hour, 2)`) |
| `refund_amount` | `NUMERIC(12, 2)` | `NOT NULL` | `0.00` | — | Số tiền đã hoàn lại khi hủy / kết thúc sớm / trụ offline (VND) |
| `status` | `VARCHAR(20)` | `NOT NULL` | `'booked'` | — | Trạng thái đặt chỗ: `'booked'` (đang giữ chỗ) \| `'closed'` (đã đóng) |

* **Ràng buộc & Chỉ mục:**
  * `PRIMARY KEY (id)`
  * `FOREIGN KEY (user_id) REFERENCES users(id)`
  * `FOREIGN KEY (charger_id) REFERENCES chargers(id)`
  * `INDEX idx_res_charger_status_time ON reservations (charger_id, status, start_time)` — tối ưu kiểm tra trùng khung giờ, tìm lịch đang giữ chỗ hiện tại và lịch sắp tới (`next_reservation`).
* **Quy tắc chuyển trạng thái `status`:**
  * `'booked'` → `'closed'` khi:
    1. User hủy lịch trước `start_time` (hoàn 100% nếu còn `>= 1 giờ`, hoàn 50% nếu `< 1 giờ`).
    2. User hoàn tất phiên sạc gắn với lịch đặt (hoàn phần dư nếu kết thúc sớm, hoặc `refund_amount = 0.00` nếu sạc quá giờ).
    3. Tác vụ nền `ticker` thu cọc do quá `end_time` mà chủ đặt không đến (`forfeit_no_show`, `refund_amount = 0.00`).
    4. Admin chuyển trụ sang `'offline'` (hoàn 100% cọc).

---

### 3.5. Bảng `sessions`
Lưu trữ thông tin phiên sạc thực tế cho cả User App (`user_id NOT NULL`) và Khách vãng lai (`user_id IS NULL`).

| Cột | Kiểu dữ liệu (PostgreSQL) | Nullable | Mặc định | Ràng buộc | Mô tả |
| --- | --- | --- | --- | --- | --- |
| `id` | `BIGSERIAL` (`BIGINT`) | `NOT NULL` | Auto-increment | `PRIMARY KEY` | Mã định danh duy nhất của phiên sạc |
| `user_id` | `BIGINT` | `NULL` | `NULL` | `FK -> users(id)` | Chủ phiên sạc; `NULL` tương ứng khách vãng lai |
| `charger_id` | `BIGINT` | `NOT NULL` | — | `FK -> chargers(id)` | Trụ sạc đang/đã thực hiện phiên |
| `start_time` | `TIMESTAMPTZ` | `NOT NULL` | — | — | Thời điểm bắt đầu phiên sạc (UTC) |
| `end_time` | `TIMESTAMPTZ` | `NULL` | `NULL` | — | Thời điểm kết thúc phiên (`NULL` khi đang sạc) |
| `total_amount` | `NUMERIC(12, 2)` | `NOT NULL` | `0.00` | — | Tổng chi phí phiên sạc tính theo thời gian thực tế (VND) |
| `status` | `VARCHAR(20)` | `NOT NULL` | `'charging'` | — | Trạng thái phiên: `'charging'` (đang sạc) \| `'completed'` (đã kết thúc) |

* **Ràng buộc & Chỉ mục:**
  * `PRIMARY KEY (id)`
  * `FOREIGN KEY (user_id) REFERENCES users(id)`
  * `FOREIGN KEY (charger_id) REFERENCES chargers(id)`
  * `INDEX idx_sessions_charger_status ON sessions (charger_id, status)` — tối ưu tìm phiên đang `'charging'` trên một trụ.
* **Thiết kế tối giản không thêm cột:**
  * Không lưu `reservation_id` trực tiếp trên `sessions`; khi chốt phiên, hệ thống suy luận lượt đặt tương ứng qua `queries.reservations.find_for_session()` (gọi trong `session_service.find_own_reservation()`) dựa trên `(charger_id, user_id, status = 'booked', start_time/end_time)`.
  * Không lưu `guest_token` trong DB; token khách vãng lai là chữ ký HMAC-SHA256 stateless sinh từ `session.id` và `session.start_time`.

---

### 3.6. Bảng `payment`
Lưu trữ bản ghi thanh toán gắn **1–1** với phiên sạc đã kết thúc.

| Cột | Kiểu dữ liệu (PostgreSQL) | Nullable | Mặc định | Ràng buộc | Mô tả |
| --- | --- | --- | --- | --- | --- |
| `id` | `BIGSERIAL` (`BIGINT`) | `NOT NULL` | Auto-increment | `PRIMARY KEY` | Mã giao dịch thanh toán |
| `session_id` | `BIGINT` | `NOT NULL` | — | `UNIQUE`, `FK -> sessions(id)` | Khóa ngoại 1–1 tới phiên sạc tương ứng |
| `user_id` | `BIGINT` | `NULL` | `NULL` | `FK -> users(id)` | Người thanh toán (`NULL` nếu là khách vãng lai) |
| `amount` | `NUMERIC(12, 2)` | `NOT NULL` | — | — | Số tiền thực tế ghi nhận thanh toán cho phiên (VND) |
| `paid_at` | `TIMESTAMPTZ` | `NULL` | `NULL` | — | Thời điểm ghi nhận thanh toán (UTC) |

* **Ràng buộc & Chỉ mục:**
  * `PRIMARY KEY (id)`
  * `UNIQUE (session_id)` (đảm bảo tối đa 1 `payment` cho mỗi `sessions.id`)
  * `FOREIGN KEY (session_id) REFERENCES sessions(id)`
  * `FOREIGN KEY (user_id) REFERENCES users(id)`
* **Lưu ý giá trị `amount`:**
  * Phiên thường / Khách vãng lai: `amount = total_amount`.
  * Phiên trong khung giờ đặt trước kết thúc sớm: `amount = MIN(total_amount, deposit_amount)`.
  * Phiên bị ngắt do Admin chuyển trụ sang `offline` (UC-09): `amount = 0.00`.

---

## 4. Tổng hợp ràng buộc toàn vẹn & Kiểm soát nghiệp vụ

### 4.1. Ràng buộc thực thi ở tầng Database (PostgreSQL Constraints)

| Bảng | Loại ràng buộc | Tên / Biểu thức |
| --- | --- | --- |
| `users` | Primary Key | `id` |
| `users` | Unique | `username` |
| `users` | Check | `ck_users_balance_integer`: `balance = TRUNC(balance)` |
| `stations` | Primary Key | `id` |
| `chargers` | Primary Key | `id` |
| `chargers` | Foreign Key | `station_id -> stations(id) ON DELETE CASCADE` |
| `chargers` | Unique | `uq_charger_station_code (station_id, code)` |
| `reservations` | Primary Key | `id` |
| `reservations` | Foreign Key | `user_id -> users(id)`, `charger_id -> chargers(id)` |
| `sessions` | Primary Key | `id` |
| `sessions` | Foreign Key | `user_id -> users(id)`, `charger_id -> chargers(id)` |
| `payment` | Primary Key | `id` |
| `payment` | Unique | `session_id` |
| `payment` | Foreign Key | `session_id -> sessions(id)`, `user_id -> users(id)` |

### 4.2. Ràng buộc thực thi ở tầng Ứng dụng (Pydantic / Service / Transaction)

| Quy tắc toàn vẹn | Vị trí kiểm soát | Chi tiết |
| --- | --- | --- |
| Miền giá trị `status` | Pydantic `Literal` & Service | `chargers.status ∈ {'available', 'charging', 'offline'}`; `reservations.status ∈ {'booked', 'closed'}`; `sessions.status ∈ {'charging', 'completed'}`. |
| Tọa độ & đơn giá trạm | `AdminStationIn` ([schemas](../backend/app/schemas/__init__.py)) | `lat ∈ [-90, 90]`, `lon ∈ [-180, 180]`, `0 < price_per_hour ≤ 100,000,000.00`. |
| Khung giờ đặt trước hợp lệ | `reservation_service.py` | `end_time > start_time`; thời lượng `15 phút` (`MIN_RESERVATION_MINUTES`) đến `24 giờ` (`MAX_RESERVATION_HOURS`); đặt trước tối thiểu `1 giờ` so với `NOW()`. |
| Chống trùng lịch đặt | `reservation_service.py` | Khóa `chargers` (`FOR UPDATE`), kiểm tra không tồn tại `reservations` cùng `charger_id` có `status = 'booked'` thỏa `existing.start_time < new_end AND existing.end_time > new_start`. |
| Tối đa 1 phiên đang chạy / trụ | `session_service.py` | Khóa `chargers` (`FOR UPDATE`), từ chối nếu đã có bản ghi `sessions` trạng thái `'charging'`. |
| Ngưỡng chặn khách vãng lai | `session_service.py` | Từ chối `user_id IS NULL` nếu trụ đang giữ chỗ hoặc còn `< 15 phút` (`GUEST_BLOCK_MINUTES`) tới `next_res.start_time`. |
| Thứ tự khóa chống deadlock | `session_service.py`, `ticker.py`, `charger_service.py` | Luôn khóa `chargers` trước rồi mới khóa `sessions` / `reservations` / `users` trong cùng transaction. |
| Chống xóa dữ liệu có lịch sử | `routers/admin.py` | Từ chối `DELETE` trạm hoặc trụ nếu trụ đã từng có bản ghi trong `sessions` hoặc `reservations`. |

---

## 5. Đối chiếu sai khác & Lưu ý kỹ thuật giữa đặc tả (`AGENTS.md`) và mã nguồn hiện tại

Qua kiểm tra trực tiếp mã nguồn tại [backend/app/models/](../backend/app/models/__init__.py), ghi nhận 3 điểm kỹ thuật cần lưu ý trong quá trình phát triển và kiểm thử:

1. **Kiểu dữ liệu `users.balance` (`NUMERIC(12, 0)` vs `NUMERIC(12, 2)`):**
   * [AGENTS.md](../AGENTS.md) mô tả `balance NUMERIC(12, 2) DEFAULT 0.00`.
   * Mã nguồn thực tế [user.py](../backend/app/models/user.py) định nghĩa `Numeric(12, 0)` kèm `CheckConstraint("balance = TRUNC(balance)", name="ck_users_balance_integer")`.
   * Tuy nhiên, các service như [pricing.py](../backend/app/services/pricing.py), [reservation_service.py](../backend/app/services/reservation_service.py), [session_service.py](../backend/app/services/session_service.py) dùng hàm `money()` làm tròn tới `0.01`. Nếu phát sinh giao dịch có phần thập phân khác `.00` (ví dụ hủy trước `< 1 giờ` hoàn 50% của số tiền lẻ hoặc kết thúc phiên sạc theo giây tạo ra số thập phân) rồi gán vào `account.balance`, PostgreSQL có thể báo lỗi vi phạm `ck_users_balance_integer` khi flush/commit.
2. **Thiếu `CHECK` constraint ở mức DB cho `status`, `price_per_hour`, `start_time < end_time`:**
   * Hiện các ràng buộc này được bảo đảm bởi FastAPI/Pydantic và Service; nếu có truy cập SQL trực tiếp ngoài backend, DB chưa tự chặn trạng thái sai hoặc khoảng thời gian ngược.
3. **Số dư âm khi sạc quá giờ (UC-08):**
   * Bảng `users` không có `CHECK (balance >= 0)`, cho phép `session_service.settle_session()` trừ `extra_amount` khi user sạc quá giờ đặt trước hoặc kết thúc phiên thường khi ví không đủ tiền (theo mô hình ví giả lập).
