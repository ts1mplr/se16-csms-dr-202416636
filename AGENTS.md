# AGENTS.md — Hệ thống Quản lý Trạm Sạc Xe Điện (Giả lập)

Tài liệu này định nghĩa kiến trúc, cấu trúc database, quy tắc nghiệp vụ, đặc tả chi tiết từng use case và hướng dẫn triển khai cho AI coding agents và lập trình viên.

---

## 1. Tổng quan & Công nghệ sử dụng

Hệ thống mô phỏng ứng dụng quản lý trạm sạc xe điện dạng giả lập, không có thông số phần cứng vật lý. Toàn bộ tiền tệ sử dụng đơn vị **VND** và tính chi phí trực tiếp theo thời gian sử dụng × đơn giá theo giờ (`price_per_hour`).

### Tech Stack
- **Database:** PostgreSQL (`TIMESTAMPTZ`, `BIGSERIAL`)
- **Backend (`/backend`):** Python, FastAPI, `SQLAlchemy[asyncio]`, `asyncpg`, `pwdlib[argon2]`, Pydantic v2
- **Frontend (`/frontend`):** React (TypeScript `.tsx`), Tailwind CSS, Leaflet.js (`react-leaflet` hoặc `leaflet`)
- **Triển khai:** Docker Compose (`docker-compose.yml` ở thư mục gốc chạy đồng thời `db`, `backend`, `frontend`)
- **Môi trường public:** **<https://csms.anhduclee.io.vn>** — đã triển khai, HTTPS, Nginx reverse proxy `/api/` → backend

### Cấu trúc thư mục chuẩn
```text
/
├── AGENTS.md
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml / requirements.txt
│   └── app/
│       ├── main.py
│       ├── core/config.py          # Settings (Singleton cấp process)
│       ├── db/
│       │   ├── session.py          # Base, engine, AsyncSessionLocal, get_db
│       │   ├── transaction.py      # transaction(db) thay @Transactional
│       │   └── queries/            # Hàm truy vấn theo bảng (thay Repository Pattern)
│       ├── seed.py
│       ├── models/
│       ├── schemas/
│       ├── routers/
│       └── services/
└── frontend/
    ├── Dockerfile
    ├── package.json
    └── src/
        ├── components/
        ├── pages/
        ├── services/
        └── types/
```

> **Quy ước kiến trúc (quan trọng):** CSMS dùng **FastAPI + SQLAlchemy thuần**, KHÔNG dùng Repository
> Pattern kiểu Spring (`JpaRepository`, `BaseRepository`, `@Component` bean). Mọi truy vấn nằm trong
> `app/db/queries/`; giao dịch quản lý bằng `async with transaction(db)`; nghiệp vụ ở `app/services/`.
> Ràng buộc này được kiểm tra tự động bởi `backend/tests/test_architecture.py`. Giải thích đầy đủ và bảng
> ánh xạ Spring Boot → FastAPI: [`docs/design-patterns-fastapi.md`](docs/design-patterns-fastapi.md).

---

## 2. Cấu trúc Database (PostgreSQL — 6 bảng tối giản)

Mọi mốc thời gian trong database sử dụng `TIMESTAMPTZ` (UTC). Mọi giá trị tiền tệ (`balance`, `price_per_hour`, `deposit_amount`, `refund_amount`, `total_amount`, `amount`) đều tính theo **VND** (`NUMERIC(12, 2)` / `NUMERIC(10, 2)`). Không sử dụng `kwh`.

```sql
CREATE TABLE users (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_admin BOOLEAN NOT NULL DEFAULT FALSE,
    balance NUMERIC(12, 2) NOT NULL DEFAULT 0.00 -- VND
);

CREATE TABLE stations (
    id BIGSERIAL PRIMARY KEY,
    address VARCHAR(255) NOT NULL,
    lat NUMERIC(9, 6) NOT NULL,
    lon NUMERIC(9, 6) NOT NULL,
    price_per_hour NUMERIC(10, 2) NOT NULL -- VND / giờ
);

CREATE TABLE chargers (
    id BIGSERIAL PRIMARY KEY,
    station_id BIGINT NOT NULL REFERENCES stations(id) ON DELETE CASCADE,
    code VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'available', -- 'available' | 'charging' | 'offline'
    CONSTRAINT uq_charger_station_code UNIQUE (station_id, code)
);

CREATE TABLE reservations (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id),
    charger_id BIGINT NOT NULL REFERENCES chargers(id),
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ NOT NULL,
    deposit_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00, -- VND
    refund_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00,  -- VND
    status VARCHAR(20) NOT NULL DEFAULT 'booked' -- 'booked' | 'closed'
);

CREATE TABLE sessions (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NULL REFERENCES users(id), -- NULL = khách vãng lai
    charger_id BIGINT NOT NULL REFERENCES chargers(id),
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ NULL,
    total_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00, -- VND
    status VARCHAR(20) NOT NULL DEFAULT 'charging' -- 'charging' | 'completed'
);

CREATE TABLE payment (
    id BIGSERIAL PRIMARY KEY,
    session_id BIGINT NOT NULL UNIQUE REFERENCES sessions(id),
    user_id BIGINT NULL REFERENCES users(id), -- NULL = khách vãng lai
    amount NUMERIC(12, 2) NOT NULL, -- VND
    paid_at TIMESTAMPTZ NULL
);

CREATE INDEX idx_stations_coords ON stations(lat, lon);
CREATE INDEX idx_res_charger_status_time ON reservations(charger_id, status, start_time);
CREATE INDEX idx_sessions_charger_status ON sessions(charger_id, status);
```

### Seed dữ liệu khởi tạo (`backend/app/seed.py`)
Chạy tự động và idempotent khi khởi động:
- Tạo sẵn tài khoản `admin` (`is_admin = TRUE`, số dư mẫu VND) và tài khoản `user` thường (`is_admin = FALSE`, số dư mẫu VND).
- Tạo sẵn các trạm sạc (`stations`) với `address`, `lat`, `lon`, `price_per_hour` (VND/giờ) và các trụ sạc (`chargers` với `code`, `status = 'available'`) để hiển thị ngay trên bản đồ Leaflet.

---

## 3. Công thức tính toán chung

- **Thời lượng tính theo giờ:** `hours = (end_dt - start_dt).total_seconds() / 3600` (với `end_dt >= start_dt`).
- **Chi phí theo giờ:** `amount = ROUND(hours * station.price_per_hour, 2)` (đơn vị: VND).
- **Đồng hồ thời gian thực:** Phiên sạc chạy theo thời gian thực (`NOW()`). Background task / tick kiểm tra định kỳ (mỗi 5–10 giây) để tự động thực thi các mốc thời gian.

---

## 4. Đặc tả chi tiết các Use Case (UC) & Trường hợp biên (EB)

### UC-01: Đăng ký, Đăng nhập & Nạp tiền ví giả lập (User App)
1. **Đăng ký / Đăng nhập:** Người dùng tạo tài khoản hoặc đăng nhập bằng `username` + `password` (hash bằng `pwdlib[argon2]`), nhận token xác thực để sử dụng các tính năng của User hoặc Admin.
2. **Nạp tiền ví giả lập:** User bấm nạp tiền (nhập số tiền VND > 0 trên giao diện) → cộng trực tiếp số tiền đó vào `users.balance`.

### UC-02: Xem bản đồ trạm sạc & Tìm kiếm theo địa chỉ (Màn hình mặc định)
1. Khi mở ứng dụng, giao diện mặc định hiển thị **bản đồ Leaflet.js** với các marker trạm sạc (`lat`, `lon`).
2. Người dùng nhập từ khóa vào **thanh tìm kiếm `address`** để lọc/tìm trạm sạc và focus bản đồ tới trạm đó.
3. Chọn trạm sạc để xem `address`, `price_per_hour` (VND/giờ), danh sách trụ (`code`, `status`, lịch đặt hiện tại/sắp tới) và các nút thao tác tương ứng.

### UC-03: Đặt trước khung giờ & Đặt cọc (Chỉ dành cho User App)
1. **Điều kiện tạo lịch:**
   - Trụ sạc không ở trạng thái `'offline'`.
   - `start_time < end_time` và thời điểm hợp lệ theo quy tắc hệ thống.
   - Không trùng với bất kỳ `reservations` nào cùng `charger_id` có `status = 'booked'` thỏa `existing.start_time < new_end AND existing.end_time > new_start`.
2. **Tính & trừ tiền cọc:**
   - `deposit_amount = ROUND(((end_time - start_time) / 3600) * station.price_per_hour, 2)` (VND).
   - Kiểm tra `users.balance >= deposit_amount`. Nếu không đủ số dư thì từ chối đặt.
   - Trừ ngay `deposit_amount` khỏi `users.balance` và tạo bản ghi `reservations` với `status = 'booked'`, `refund_amount = 0.00`.

### UC-04: Hủy lịch đặt trước & Hoàn cọc theo thời gian hủy
Khi User hủy một `reservations` đang có `status = 'booked'` trước `start_time`:
1. **Hủy trước `start_time` >= 1 giờ:**
   - Hoàn **100%** tiền cọc: `refund_amount = deposit_amount`.
   - Cộng `refund_amount` vào `users.balance`, chuyển `reservations.status = 'closed'`.
2. **Hủy trước `start_time` < 1 giờ:**
   - Hoàn **50%** tiền cọc: `refund_amount = ROUND(deposit_amount * 0.5, 2)`.
   - Cộng `refund_amount` vào `users.balance`, chuyển `reservations.status = 'closed'`.
3. **Trả trụ nếu đang rảnh:** Nếu trụ không có phiên `'charging'` và không còn lịch `'booked'` nào đang giữ chỗ, đảm bảo `chargers.status` sẵn sàng (`'available'`).

### UC-05: Bắt đầu phiên sạc (User App & Khách vãng lai)
1. **Trụ đang `'offline'`:** Từ chối bắt đầu sạc với mọi đối tượng.
2. **Đang trong khung giờ giữ chỗ của một `reservation` (`booked` và `NOW() >= res.start_time`):**
   - Trụ tự động giữ cho chủ `reservation`: chỉ cho phép `user_id == res.user_id` bắt đầu sạc.
   - Chặn mọi User khác và mọi Khách vãng lai (`user_id IS NULL`) bắt đầu sạc trên trụ này.
   - Khi chủ `reservation` bắt đầu sạc: tạo `sessions` (`user_id = res.user_id`, `charger_id`, `start_time = NOW()`, `status = 'charging'`), đổi `chargers.status = 'charging'`.
3. **Trụ đang `'available'` và không bị giữ chỗ bởi `reservation` hiện tại:**
   - **Nếu là Khách vãng lai (`user_id IS NULL`):**
     - Tìm `reservation` (`status = 'booked'`, `start_time > NOW()`) gần nhất của trụ đó (`next_res`).
     - Nếu tồn tại `next_res` và `(next_res.start_time - NOW()) < 15 phút`: **từ chối** cho khách vãng lai bắt đầu sạc.
     - Nếu không có `next_res` HOẶC `(next_res.start_time - NOW()) >= 15 phút`: tạo `sessions` (`user_id = NULL`, `charger_id`, `start_time = NOW()`, `status = 'charging'`), đổi `chargers.status = 'charging'`.
   - **Nếu là User app (`user_id IS NOT NULL`):**
     - Bắt đầu sạc bình thường: tạo `sessions` (`user_id`, `charger_id`, `start_time = NOW()`, `status = 'charging'`), đổi `chargers.status = 'charging'`.

### UC-06: Kết thúc phiên sạc chủ động & Thanh toán / Hoàn tiền
Khi người đang sạc bấm kết thúc phiên (hoặc hệ thống chốt phiên):
1. Đặt `end_time = NOW()`, tính `total_amount = ROUND(((end_time - start_time) / 3600) * station.price_per_hour, 2)`, đổi `sessions.status = 'completed'`.
2. **Nếu là Khách vãng lai (`user_id IS NULL`):**
   - Khách vãng lai thanh toán sau khi sạc xong theo `total_amount` (VND): ghi bản ghi `payment` (`session_id`, `user_id = NULL`, `amount = total_amount`, `paid_at = NOW()`).
   - Chuyển `chargers.status = 'available'`.
3. **Nếu là User app (`user_id IS NOT NULL`):**
   - **Trường hợp sạc trong khung giờ của một `reservation` (`booked`) và kết thúc sớm (`NOW() < res.end_time`):**
     - Tiền cọc `deposit_amount` đã trả trước đó dùng để thanh toán phần sạc thực tế (`actual_paid = MIN(total_amount, deposit_amount)`).
     - Phần tiền cọc dư được hoàn lại: `refund_amount = MAX(0, deposit_amount - actual_paid)`, cộng `refund_amount` vào `users.balance`.
     - Chuyển `reservations.status = 'closed'`.
     - Ghi `payment` (`amount = actual_paid`, `paid_at = NOW()`).
     - Đưa `chargers.status = 'available'` **ngay lập tức** để người khác (kể cả khách vãng lai) có thể vào sạc nếu đủ điều kiện.
   - **Trường hợp sạc bình thường không có `reservation` (hoặc sạc quá giờ `res.end_time`):**
     - Nếu có `reservation` gắn với khung giờ trước đó: phần trong cọc đã được tính; phần vượt quá cọc là `extra_amount = MAX(0, total_amount - deposit_amount)`, trừ `extra_amount` từ `users.balance` (nếu số dư âm/thiếu theo mô hình giả lập, xử lý rõ ở tầng service) và cập nhật `reservations.status = 'closed'`.
     - Nếu sạc không qua `reservation`: trừ `total_amount` từ `users.balance` và ghi `payment` (`amount = total_amount`, `paid_at = NOW()`).
     - Chuyển `chargers.status = 'available'`.

### UC-07: Ngắt phiên tự động khi chạm mốc `start_time` của lượt đặt trước kế tiếp
- Ví dụ: Khách vãng lai (hoặc người đang sạc) bắt đầu sạc lúc `03:45` (khi còn `>= 15 phút` tới `04:00`), và `04:00–05:00` đã có `reservation` (`status = 'booked'`).
- Khi thời gian thực chạm mốc `NOW() >= next_res.start_time` (`04:00`):
  1. Hệ thống **ngắt lập tức** phiên `sessions` đang `'charging'` tại `end_time = next_res.start_time`.
  2. Tính `total_amount` theo thời gian thực tế tới `next_res.start_time`, đổi `sessions.status = 'completed'`.
  3. Ghi bản ghi `payment` (nếu là khách vãng lai thì ghi nhận khoản thanh toán sau sạc của phiên tới mốc ngắt; nếu là user thì trừ/đối soát theo quy tắc user).
  4. Trụ chuyển sang trạng thái sẵn sàng phục vụ chủ `next_res` (`chargers.status = 'available'` cho tới khi chủ `next_res` bắt đầu sạc thì chuyển `'charging'`, đồng thời chặn người khác).

### UC-08: Sạc quá giờ đặt trước (`NOW() > res.end_time`)
- Nếu user đang sạc trong `reservation` và đã quá `res.end_time`:
  - **Kể cả khi có `reservation` khác đặt ngay sau (ví dụ cách `res.end_time` 15 phút hoặc bất kỳ lúc nào):** phiên **vẫn tiếp tục sạc**, không tự ngắt ở `res.end_time` hay 15 phút trước lượt sau.
  - Phiên chỉ bị ngắt khi **chạm đúng mốc `next_res.start_time`** của người đặt sau (theo UC-07) hoặc khi user chủ động kết thúc phiên.
  - Phần chi phí phát sinh vượt quá `deposit_amount` (`extra_amount = MAX(0, total_amount - deposit_amount)`) được tính thêm và trừ vào `users.balance` khi phiên kết thúc (`refund_amount = 0.00`).

### UC-09: Admin quản lý trạm, trụ & chuyển trụ sang `offline`
Khi Admin chuyển `chargers.status = 'offline'`, xử lý toàn bộ trong **1 database transaction**:
1. **Nếu trụ đang có phiên sạc (`sessions.status = 'charging'`):**
   - Ngắt phiên ngay (`end_time = NOW()`, `status = 'completed'`).
   - **Nếu là User app (`user_id IS NOT NULL`):** Hoàn lại **100%** tiền cho user (hoàn tiền cọc nếu đang dùng `reservation` và/hoặc hoàn lại toàn bộ tiền phiên bị ngắt vào `users.balance`, không thu phí phiên đó; `total_amount = 0.00` hoặc hoàn trả tương ứng để user không chịu thiệt).
   - **Nếu là Khách vãng lai (`user_id IS NULL`):** **Không tính tiền** (`total_amount = 0.00`), ghi `payment` với `amount = 0.00`, `paid_at = NOW()`.
2. **Nếu trụ có các lượt đặt trước (`reservations.status = 'booked'`) bị ảnh hưởng:**
   - Hoàn **100%** `deposit_amount` cho từng lượt đặt (`refund_amount = deposit_amount`, cộng lại vào `users.balance`) và chuyển `reservations.status = 'closed'`.
3. Chuyển `chargers.status = 'offline'`; khi ở trạng thái này, không ai có thể đặt chỗ hoặc bắt đầu sạc cho tới khi Admin chuyển lại `'available'`.

---

## 5. Các trường hợp biên (Edge Cases) cần kiểm thử kỹ

- **EB-01 (Khách vãng lai sát giờ đặt trước `< 15 phút`):** Còn 10 phút tới `next_res.start_time` → từ chối cho khách vãng lai mở phiên.
- **EB-02 (Khách vãng lai vào sớm `>= 15 phút` rồi chạm giờ đặt sau):** Vào lúc `03:45` (còn 15 phút tới `04:00`), đúng `04:00` bị ngắt phiên ngay lập tức và nhường chỗ cho chủ lịch `04:00–05:00`.
- **EB-03 (Chủ đặt trước không đến & không hủy):** Quá `res.end_time` mà không có phiên sạc của chủ đặt → mất **100%** cọc (`refund_amount = 0.00`), chuyển `reservations.status = 'closed'`, trả trụ về `'available'` (nếu không có người khác đang sạc).
- **EB-04 (Chủ đặt trước tới muộn trong khung giờ):** Đặt `03:00–04:00`, `03:20` mới tới → vẫn được sạc trong phần thời gian còn lại tới `04:00`.
- **EB-05 (Sạc xong sớm trong khung giờ đặt):** Đặt `03:00–04:00`, sạc xong lúc `03:30` → hoàn phần tiền cọc dư của 30 phút chưa dùng, đóng `reservation`, mở trụ `'available'` ngay cho người tiếp theo.
- **EB-06 (Sạc quá giờ đặt trước khi có lượt đặt sau):** Đặt `03:00–04:00`, có người đặt tiếp từ `04:15–05:00` → từ `04:00` vẫn tiếp tục sạc bình thường, tính thêm tiền vượt cọc, đến đúng `04:15` mới ngắt phiên.
- **EB-07 (Tranh chấp đồng thời / Race Condition):** Hai request cùng bấm bắt đầu sạc hoặc cùng đặt một khung giờ → dùng `SELECT ... FOR UPDATE` trên `chargers` trong transaction để chỉ một thao tác thành công.
- **EB-08 (Admin bật `offline` khi có cả phiên đang chạy lẫn lịch đặt `booked` sắp tới):** Vừa ngắt phiên (hoàn 100% cho user / không tính tiền khách vãng lai), vừa hoàn 100% cọc cho các `reservations` (`booked`) và đóng chúng trong cùng một transaction.

---

## 6. Yêu cầu giao diện Frontend (`/frontend`)

1. **Màn hình mặc định:** Bản đồ Leaflet.js hiển thị các trạm sạc (`lat`, `lon`) và thanh tìm kiếm lọc theo `address` để focus/chọn trạm nhanh.
2. **Chi tiết trạm & Thao tác sạc/đặt chỗ:** Hiển thị `address`, `price_per_hour` (VND), danh sách trụ (`code`, `status`, trạng thái giữ lịch đặt), hỗ trợ nạp tiền ví giả lập cho User, đặt trước khung giờ, bắt đầu/kết thúc phiên cho cả User và Khách vãng lai.
3. **Giao diện riêng cho Admin:** Khi đăng nhập bằng tài khoản `is_admin = true`, hiển thị giao diện quản trị riêng để thêm/sửa/xóa trạm & trụ, chuyển trụ sang `offline`/`available` (kèm thông báo hoàn tiền/ngắt phiên tự động), và theo dõi phiên sạc, đặt chỗ, thanh toán.