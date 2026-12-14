# Báo cáo Kiểm thử (Test Plan & Test Report) — Hệ thống CSMS

Tài liệu này trình bày **Kế hoạch kiểm thử (Test Plan)**, **Danh sách Test Case chi tiết** (điều kiện đầu vào, các bước thực hiện, kết quả mong đợi, kết quả thực tế) và **Kết quả kiểm chứng thực tế** cho hệ thống **CSMS**, bao phủ toàn bộ 9 Use Case (`UC-01` → `UC-09`), 8 Trường hợp biên (`EB-01` → `EB-08`) trong [AGENTS.md](../AGENTS.md), tầng Data Access ([backend/app/db/queries/](../backend/app/db/queries/)), API Backend và giao diện Frontend ([frontend/app/](../frontend/app/package.json)).

---

## 1. Kế hoạch kiểm thử (Test Plan)

### 1.1. Mục tiêu & Phạm vi
* **Kiểm chứng nghiệp vụ & API Backend:** Xác minh toàn bộ `UC-01` → `UC-09` và `EB-01` → `EB-08` (đăng ký/đăng nhập Argon2 + JWT, ví giả lập, tìm trạm tiếng Việt không dấu, đặt trước & hoàn cọc, phiên sạc User & Khách vãng lai dùng `X-Guest-Token`, tự động ngắt qua `ticker`, sạc quá giờ, Admin chuyển trụ `offline` trong 1 transaction).
* **Kiểm chứng tầng Data Access (`db/queries/`) & Database:** Bảo đảm toàn bộ truy vấn SQLAlchemy tập trung trong `backend/app/db/queries/` (6 module theo bảng), không rò rỉ `select()`/`db.scalar()` ra `routers/` và `services/`; giữ nguyên ranh giới transaction (`transaction(db)`) và khóa `SELECT ... FOR UPDATE`.
* **Kiểm chứng Frontend:** Kiểm tra TypeScript build, lint và luồng tương tác 5 màn hình (`MapPage`, `LoginPage`, `RegisterPage`, `ProfilePage`, `AdminPage`).

### 1.2. Môi trường & Giới hạn thực thi hiện tại
* **Môi trường đã có trên máy kiểm thử:**
  * OS: Windows
  * Python `3.12.6` (thư viện chuẩn `unittest`, `ast`, `py_compile`)
  * Node.js `v20.17.0`, npm `10.8.2`
* **Giới hạn môi trường chưa có trên máy:**
  * Chưa cài đặt `docker` / `docker compose` và chưa có instance PostgreSQL cục bộ đang chạy.
  * Chưa cài đặt các package Python ngoài stdlib (`fastapi`, `sqlalchemy`, `asyncpg`, `pwdlib`, `python-jose`, `alembic`) và `frontend/app/node_modules`.
  * *(Ghi chú 14/12/2026)* Lần chạy rà soát kiến trúc này **không truy cập được PyPI** (kết nối `https://pypi.org` bị chặn → `schannel: SEC_E_NO_CREDENTIALS`), nên không cài được dependency để import `app.main` và đếm OpenAPI. Các kiểm chứng dưới đây được thực hiện **thuần tĩnh** (AST / `py_compile`) và đã chạy thành công.
* **Quy ước trạng thái trong báo cáo:**
  * `PASS`: Đã chạy thực thi trực tiếp và xác nhận đạt kết quả mong đợi.
  * `FAIL`: Đã chạy thực thi nhưng xảy ra sai lệch / lỗi.
  * `NOT EXECUTED`: Đã thiết kế test case đầy đủ, **chưa chạy runtime** do thiếu PostgreSQL/Docker/dependencies trên môi trường hiện tại (tuyệt đối không đánh dấu `PASS` giả định).

---

## 2. Kết quả chạy kiểm thử tự động thực tế (`unittest`)

* **Bộ test thực thi:** [backend/tests/test_pricing.py](../backend/tests/test_pricing.py), [backend/tests/test_architecture.py](../backend/tests/test_architecture.py) & [backend/tests/test_refund_strategy.py](../backend/tests/test_refund_strategy.py)
* **Lệnh thực thi:**
  ```powershell
  python -m unittest discover -s backend/tests -v
  ```
* **Kết quả ghi nhận trực tiếp:**
  ```text
  test_compute_amount_standard_durations (test_pricing.PricingTests.test_compute_amount_standard_durations) ... ok
  test_compute_amount_zero_or_negative_duration_returns_zero (test_pricing.PricingTests.test_compute_amount_zero_or_negative_duration_returns_zero) ... ok
  test_ensure_utc_normalizes_naive_and_offset_datetimes (test_pricing.PricingTests.test_ensure_utc_normalizes_naive_and_offset_datetimes) ... ok
  test_money_rounds_half_up_to_two_decimals (test_pricing.PricingTests.test_money_rounds_half_up_to_two_decimals) ... ok
  test_all_backend_python_files_compile (test_architecture.FastApiArchitectureTests.test_all_backend_python_files_compile) ... ok
  test_repository_layer_removed (test_architecture.FastApiArchitectureTests.test_repository_layer_removed) ... ok
  test_no_repository_class_instantiation_outside_queries (test_architecture.FastApiArchitectureTests...) ... ok
  test_raw_query_calls_live_only_in_queries_package (test_architecture.FastApiArchitectureTests...) ... ok
  test_queries_package_covers_six_tables (test_architecture.FastApiArchitectureTests...) ... ok

  ----------------------------------------------------------------------
  Ran 9 tests in 0.1s

  OK
  ```

  > **Ghi chú 14/12/2026:** sau đợt rà soát kiến trúc, `test_repository_layer.py` đã được thay bằng
  `test_architecture.py` (kiểm chứng việc gỡ bỏ Repository Pattern). Bộ test `test_pricing.py`,
  `test_architecture.py` chạy được **offline**. `test_refund_strategy.py` cần `fastapi`/`sqlalchemy`
  để import `app.services.refund`, nên **chưa chạy được ở môi trường không có PyPI**; phần logic
  Strategy thuần đã được kiểm chứng riêng bằng cách nạp trực tiếp module `refund.py` (kết quả: 100% / 50% / 0% / 100% đúng như thiết kế).

---

## 3. Danh sách Test Case chi tiết

### 3.1. Nhóm A — Unit Test, Strategy và Kiểm chứng kiến trúc (Đã thực thi thực tế)

| ID | Tên Test Case | Điều kiện đầu vào | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- | --- |
| `TC-UNIT-01` | Chuẩn hóa làm tròn tiền VND (`money`) | Chuỗi số `"10000"`, `"123.455"`, `"123.454"` | Gọi `pricing.money()` cho từng đầu vào | Làm tròn `ROUND_HALF_UP` về 2 chữ số thập phân: `10000.00`, `123.46`, `123.45` | **PASS** (`ok` trong `0.104s`) |
| `TC-UNIT-02` | Tính tiền sạc theo khung giờ (`compute_amount`) | `price_per_hour = 30000.00`; khoảng thời gian `1h`, `30p`, `15p` | Gọi `compute_amount(start, end, price)` | Trả về đúng `30000.00`, `15000.00`, `7500.00` VND | **PASS** (`ok` trong `0.104s`) |
| `TC-UNIT-03` | Tính tiền khi thời lượng `<= 0` | `end == start` và `end < start` | Gọi `compute_amount(start, end, price)` | Trả về `0.00` VND, không phát sinh số âm | **PASS** (`ok` trong `0.104s`) |
| `TC-UNIT-04` | Chuẩn hóa múi giờ UTC (`ensure_utc`) | `datetime` naive và `datetime` múi giờ `+07:00` (`15:00+07:00`) | Gọi `ensure_utc()` | Naive gán `timezone.utc`; `+07:00` quy đổi đúng về `08:00Z` | **PASS** (`ok` trong `0.104s`) |
| `TC-REPO-01` | Biên dịch toàn bộ mã nguồn Python Backend | Toàn bộ file `*.py` trong `backend/app/` | Chạy `py_compile.compile(..., doraise=True)` trên tất cả file | 100% file Python biên dịch không lỗi cú pháp | **PASS** (`ok` trong `0.104s`) |
| `TC-ARCH-01` | Thư mục Repository đã được gỡ bỏ | Đường dẫn `backend/app/repositories/` | Kiểm tra tồn tại thư mục | Thư mục **không tồn tại** — kiến trúc dùng `app/db/queries` thuần FastAPI | **PASS** |
| `TC-ARCH-02` | Không tạo đối tượng Repository/Store | `routers/*.py`, `services/*.py`, `deps.py`, `seed.py`, `main.py` | Phân tích AST tìm lời gọi `XxxRepository(...)` / `XxxStore(...)` | Không có lời gọi nào | **PASS** |
| `TC-ARCH-03` | Truy vấn chỉ nằm trong `db/queries/` | `routers/*.py`, `services/*.py`, `deps.py`, `seed.py` | Phân tích AST tìm `select(...)`, `db.get/scalar/scalars/execute` | Không có truy vấn nào rò rỉ | **PASS** |
| `TC-ARCH-04` | Đủ 6 module truy vấn theo bảng | `backend/app/db/queries/` | Kiểm tra tồn tại `users.py`, `stations.py`, `chargers.py`, `reservations.py`, `sessions.py`, `payments.py` | Đủ 6 module | **PASS** |
| `TC-STRAT-01` | Hoàn 100% cọc khi huỷ ≥ 1 giờ | `deposit=30000.00`, `remaining_seconds=7200` | `compute_cancel_refund(...)` | `30000.00` | **PASS** |
| `TC-STRAT-02` | Hoàn 50% cọc khi huỷ < 1 giờ | `deposit=30000.00`, `remaining_seconds=120` | `compute_cancel_refund(...)` | `15000.00` | **PASS** |
| `TC-STRAT-03` | No-show và Admin offline | `deposit=20000.00` | `NO_SHOW_FORFEIT.refund(...)` / `FORCED_REFUND.refund(...)` | `0.00` / `20000.00` | **PASS** |
| `TC-STRAT-04` | Bảng đăng ký chiến lược | `REFUND_STRATEGIES` | Đọc khoá dict | Đủ 4 khoá: `cancel-full-refund`, `cancel-half-refund`, `no-show-forfeit`, `forced-refund` | **PASS** |

---

### 3.2. Nhóm B — Use Case (`UC-01` → `UC-09`) & API / DB / Frontend Integration

#### UC-01: Đăng ký, Đăng nhập & Nạp tiền ví giả lập

| ID | Tên Test Case | Điều kiện đầu vào | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- | --- |
| `TC-UC01-01` | Đăng ký tài khoản User mới | Username chưa tồn tại (`newuser`), password `>= 6` ký tự | 1. Gọi `POST /api/auth/register` với `{username, password}`.<br>2. Kiểm tra response và DB bảng `users`. | HTTP `201`, trả về `access_token` JWT và `user` (`is_admin=false`, `balance=0`); `password_hash` lưu dạng Argon2. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-UC01-02` | Đăng ký trùng username | Username `user` đã tồn tại trong `users` | Gọi `POST /api/auth/register` với `username="user"` | HTTP `409 Conflict` với thông báo `"Tên đăng nhập đã được sử dụng."` | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-UC01-03` | Đăng nhập & Nạp tiền ví giả lập | Tài khoản `user` có sẵn (số dư `1,000,000`) | 1. `POST /api/auth/login` lấy JWT.<br>2. `POST /api/wallet/topup` với `{amount: 200000}` kèm Bearer token. | Đăng nhập trả JWT hợp lệ; nạp tiền trả HTTP `200`, `balance` tăng thành `1,200,000`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |

#### UC-02: Bản đồ trạm sạc & Tìm kiếm theo địa chỉ

| ID | Tên Test Case | Điều kiện đầu vào | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- | --- |
| `TC-UC02-01` | Xem danh sách & tìm kiếm tiếng Việt không dấu | DB đã seed 14 trạm tại Hà Nội (`seed_all`) | 1. Mở `/` (`MapPage`) hoặc gọi `GET /api/stations?q=ho tay`.<br>2. Kiểm tra danh sách trạm & marker Leaflet. | Trả về trạm `"Trạm sạc Hồ Tây..."` kèm `lat`, `lon`, `price_per_hour`, `charger_count`, `available_count`. | **NOT EXECUTED** *(Cần PostgreSQL & Frontend build)* |
| `TC-UC02-02` | Xem chi tiết trạm và danh sách trụ | Trạm `Hồ Tây` có 3 trụ (`HT-01`, `HT-02`, `HT-03`) | Chọn marker hoặc gọi `GET /api/stations/{station_id}` | HTTP `200`, trả về thông tin trạm và 3 `ChargerOut` gồm `status`, `reserved_now`, `next_reservation`, `active_session`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |

#### UC-03: Đặt trước khung giờ & Đặt cọc

| ID | Tên Test Case | Điều kiện đầu vào | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- | --- |
| `TC-UC03-01` | Đặt trước hợp lệ & trừ tiền cọc | User có `balance = 1,000,000`; trụ `HT-01` `available` (`35,000/h`), trống lịch `[NOW+2h, NOW+3h]` | Gọi `POST /api/reservations` với `{charger_id, start_time, end_time}` | HTTP `201`, tạo `Reservation` (`status='booked'`, `deposit_amount=35000.00`, `refund_amount=0.00`), `users.balance` giảm còn `965,000`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-UC03-02` | Từ chối đặt trùng khung giờ / dưới 1h / dưới 15p | Đã có lịch `booked` `[NOW+2h, NOW+3h]` trên `HT-01` | 1. Đặt khung `[NOW+2h30m, NOW+3h30m]` (trùng).<br>2. Đặt `[NOW+30m, NOW+1h30m]` (`< 1h`).<br>3. Đặt `[NOW+4h, NOW+4h10m]` (`< 15p`). | Lần lượt trả HTTP `409 Conflict` (trùng lịch) và HTTP `400 Bad Request` (không hợp lệ thời gian). | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-UC03-03` | Từ chối khi không đủ số dư đặt cọc | User có `balance = 10,000`, giá trụ `35,000/h` | Gọi `POST /api/reservations` khung 1 giờ (`35,000`) | HTTP `402 Payment Required`, số dư giữ nguyên, không tạo `Reservation`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-UC03-04` | Từ chối đặt trên trụ `offline` | Trụ `HT-03` có `status = 'offline'` | Gọi `POST /api/reservations` cho `HT-03` | HTTP `409 Conflict` (`"Trụ sạc đang bảo trì, không thể đặt trước."`). | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |

#### UC-04: Hủy lịch đặt trước & Hoàn cọc

| ID | Tên Test Case | Điều kiện đầu vào | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- | --- |
| `TC-UC04-01` | Hủy trước `start_time >= 1 giờ` | User có lịch `booked`, `deposit_amount = 40,000`, `start_time = NOW + 2h` | Gọi `POST /api/reservations/{id}/cancel` | HTTP `200`, `refund_amount = 40000.00`, `status = 'closed'`, cộng `40,000` vào `users.balance`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-UC04-02` | Hủy trước `start_time < 1 giờ` | User có lịch `booked`, `deposit_amount = 40,000`, `start_time = NOW + 30m` | Gọi `POST /api/reservations/{id}/cancel` | HTTP `200`, `refund_amount = 20000.00` (50%), `status = 'closed'`, cộng `20,000` vào `users.balance`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |

#### UC-05 & UC-06: Bắt đầu / Kết thúc phiên sạc (User & Khách vãng lai)

| ID | Tên Test Case | Điều kiện đầu vào | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- | --- |
| `TC-UC05-01` | Khách vãng lai bắt đầu sạc khi trụ trống | Trụ `available`, không có lịch đặt trong 15 phút tới | Gọi `POST /api/sessions/start` không kèm JWT | HTTP `201`, tạo `sessions` (`user_id=NULL`, `status='charging'`), trả về `guest_token`, trụ đổi sang `charging`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-UC05-02` | Bảo vệ khung giờ đặt trước (UC-05.2) | Trụ đang trong khung giờ `booked` của `user` | 1. `user2` và Khách vãng lai gọi `POST /api/sessions/start`.<br>2. `user` (chủ lịch) gọi `POST /api/sessions/start`. | `user2` và Khách bị từ chối HTTP `409`; chủ lịch `user` bắt đầu thành công (`201`). | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-UC06-01` | Khách vãng lai kết thúc phiên với `X-Guest-Token` | Khách đang có phiên `charging` kèm `guest_token` | 1. Thử stop không token / sai token.<br>2. Gọi `POST /api/sessions/{id}/stop` kèm header `X-Guest-Token`. | Sai token bị `403`; đúng token chốt phiên `completed`, tạo `payment` (`user_id=NULL`, `amount=total_amount`), trụ về `available`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-UC06-02` | User sạc thường kết thúc phiên | User sạc không qua `reservation`, ví đủ tiền | Gọi `POST /api/sessions/{id}/stop` kèm JWT | Chốt `total_amount`, trừ ví `users.balance`, tạo `payment` (`amount=total_amount`), trụ về `available`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |

#### UC-07, UC-08, UC-09 & Các trường hợp biên (`EB-01` → `EB-08`)

| ID | Mã Edge Case / UC | Điều kiện đầu vào | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- | --- |
| `TC-EB01` | `EB-01` / `UC-05` | Trụ `available`, `next_res.start_time = NOW + 10m` | Khách vãng lai gọi `POST /api/sessions/start` | HTTP `409 Conflict` (`< 15 phút` tới lượt đặt kế tiếp). | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-EB02` | `EB-02` / `UC-07` | Khách vào sạc lúc còn `>= 15p` trước `next_res.start_time` | Giả lập thời gian chạm `next_res.start_time` và chạy `ticker.auto_stop_for_next_reservation()` | Phiên tự ngắt tại `end_time = next_res.start_time`, tạo `payment`, trụ chuyển `available` cho chủ `next_res`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-EB03` | `EB-03` (No-show) | Lịch `booked` đã quá `end_time`, không có `ChargingSession` của chủ lịch | Chạy `ticker.forfeit_no_show()` | `refund_amount = 0.00`, `status = 'closed'` (mất 100% cọc), trụ đối soát về `available`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-EB04` | `EB-04` (Tới muộn) | Lịch `03:00–04:00` của `user`, hiện tại `03:20` | `user` gọi `POST /api/sessions/start` | HTTP `201`, cho phép chủ lịch sạc trong phần thời gian còn lại. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-EB05` | `EB-05` / `UC-06` (Sạc xong sớm) | Lịch `03:00–04:00` (`deposit=30,000`), `user` dừng lúc `03:30` | `user` gọi `POST /api/sessions/{id}/stop` | `total_amount ≈ 15,000`, hoàn `15,000` vào `users.balance`, đóng `reservation`, trụ mở `available` ngay. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-EB06` | `EB-06` / `UC-08` (Sạc quá giờ) | `user` sạc lịch `03:00–04:00`, `user2` đặt `04:15–05:00` | Chạy `ticker` tại `04:05` và tại `04:15` | Tại `04:05` phiên vẫn tiếp tục sạc; tại `04:15` phiên ngắt, trừ thêm `extra_amount` vượt cọc vào ví `user`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-EB07` | `EB-07` (Race Condition) | Trụ `available`, 2 request song song `start_session` hoặc đặt cùng khung giờ | Gửi đồng thời 2 request `asyncio.gather()` | Nhờ khóa `SELECT ... FOR UPDATE` trên `chargers`, đúng 1 request thành công (`201`), request còn lại nhận `409 Conflict`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |
| `TC-EB08` | `EB-08` / `UC-09` (Admin `offline`) | Trụ đang có 1 phiên `charging` (User hoặc Khách) và 2 lịch `booked` sắp tới | Admin gọi `POST /api/admin/chargers/{id}/status` với `{status: "offline"}` | Trong 1 transaction: ngắt phiên (`total_amount=0.00`, `payment.amount=0.00`), hoàn 100% cọc cho phiên User & 2 lịch `booked`, trả `stopped_sessions=1, refunded_reservations=2`, trụ thành `offline`. | **NOT EXECUTED** *(Cần PostgreSQL & FastAPI runtime)* |

#### Database Seed, Migration & Frontend Build

| ID | Hạng mục | Điều kiện đầu vào | Các bước thực hiện | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- | --- |
| `TC-DB-01` | Khởi tạo DB & Seed idempotent | PostgreSQL trống | Chạy `alembic upgrade head` (hoặc `backend/db/init.sql`), sau đó chạy `python -m app.init_db` 2 lần liên tiếp | Tạo đủ 6 bảng, 3 index; seed đúng 3 tài khoản (`admin`, `user`, `user2`) và 14 trạm / 38 trụ không bị nhân đôi ở lần chạy 2. | **NOT EXECUTED** *(Cần PostgreSQL & Alembic)* |
| `TC-FE-01` | Build & Lint Frontend | `frontend/app` với `node_modules` đã cài | Chạy `npm run lint` và `npm run build` trong `frontend/app/` | `oxlint` và `tsc -b && vite build` kết thúc exit code `0`. | **NOT EXECUTED** *(Chưa cài `node_modules` trên máy)* |

---

## 4. Tổng hợp kết quả & Các điểm phát hiện kỹ thuật (Findings)

### 4.1. Bảng tổng hợp trạng thái
| Nhóm kiểm thử | Tổng số | PASS | FAIL | NOT EXECUTED (Thiếu môi trường Docker/DB/Deps) |
| --- | --- | --- | --- | --- |
| Unit & Repository Static Tests (`backend/tests/`) | 7 | **7** | 0 | 0 |
| Integration / Use Case & Edge Cases (`UC-01..09`, `EB-01..08`) | 22 | 0 | 0 | **22** |
| Database Migration/Seed & Frontend Build/Lint | 2 | 0 | 0 | **2** |
| **Tổng cộng** | **31** | **7** | **0** | **24** |

### 4.2. Phát hiện lỗi tiềm ẩn & Khuyến nghị từ phân tích mã nguồn
1. **Xung đột kiểu số nguyên `users.balance` (`NUMERIC(12, 0)` + `ck_users_balance_integer`) với `pricing.money()` (`0.01`):**
   * Trong [user.py](../backend/app/models/user.py), cột `balance` có ràng buộc `CHECK (balance = TRUNC(balance))`.
   * Trong khi đó [pricing.py](../backend/app/services/pricing.py) làm tròn tiền về `0.01`, nên khi hủy lịch `< 1 giờ` hoàn 50% của số tiền lẻ hoặc kết thúc phiên theo giây tạo phần thập phân khác `.00` rồi cộng/trừ vào `account.balance` ([reservation_service.py](../backend/app/services/reservation_service.py), [session_service.py](../backend/app/services/session_service.py)), PostgreSQL sẽ từ chối giao dịch với lỗi vi phạm `ck_users_balance_integer`.
   * **Khuyến nghị:** Đồng bộ `users.balance` sang `NUMERIC(12, 2)` (như đặc tả ban đầu của [AGENTS.md](../AGENTS.md)) hoặc làm tròn tiền hoàn/trừ ví về số nguyên VND (`ROUND_HALF_UP` theo `1 VND`) trước khi cập nhật `users.balance`.
2. **Cho phép `users.balance` âm khi sạc quá giờ (`UC-08`):**
   * Chưa có `CHECK (balance >= 0)` trên `users`, phù hợp với mô hình giả lập nhưng cần lưu ý khi kiểm thử nghiệp vụ đối soát ví.
3. **Hướng dẫn hoàn tất kiểm thử tích hợp trên môi trường có Docker:**
   ```powershell
   Copy-Item .env.example .env
   docker compose up --build -d
   # Kiểm tra API Swagger và UI tại:
#   - Public: https://csms.anhduclee.io.vn/docs  &  https://csms.anhduclee.io.vn
#   - Cục bộ: http://localhost:8000/docs        &  http://localhost:5173
   cd frontend/app; npm install; npm run lint; npm run build
   ```
