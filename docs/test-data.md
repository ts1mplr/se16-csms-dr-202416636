# Test Data — Bộ dữ liệu kiểm thử CSMS

Tài liệu này tổng hợp toàn bộ **dữ liệu mẫu và fixture kiểm thử** của hệ thống CSMS (Dòng 21 checklist bàn giao), bao gồm dữ liệu seed nền mặc định, fixture cô lập trong bộ test tự động `pytest` và bộ giá trị biên dùng cho kiểm thử thủ công.

---

## 1. Tổng hợp các nguồn Test Data trong dự án

| Nguồn | Vị trí | Phạm vi sử dụng | Tính chất |
| --- | --- | --- | --- |
| **1. Seed dữ liệu nền (`seed.py`)** | [`backend/app/seed.py`](../backend/app/seed.py) | Chạy tự động khi backend khởi động (`lifespan`); dùng cho demo, kiểm thử thủ công và `/api/stations` | Idempotent, an toàn khi restart, không PII thật |
| **2. Fixture tự sinh (`pytest`)** | [`tests/smoke/test_csms_e2e.py`](../tests/smoke/test_csms_e2e.py) | Chạy kiểm thử tự động unit + tích hợp HTTP API trên PostgreSQL | Cô lập bằng `uuid4().hex` để không đụng dữ liệu giữa các lần chạy |
| **3. Bộ dữ liệu biên & đối soát** | [`docs/test-plan.md`](./test-plan.md), [`docs/test-scenario.md`](./test-scenario.md) | Kịch bản E2E-1..E2E-3 và các ca kiểm tra biên (`EB-01`..`EB-08`) | Chuẩn hóa đơn giá (`60.000`, `35.000`, `40.000` ₫/giờ) và mốc UTC |

---

## 2. Nguồn 1 — Dữ liệu Seed mặc định (`backend/app/seed.py`)

### 2.1 Tài khoản khởi tạo

| Vai trò | Tên đăng nhập | Mật khẩu | Số dư mặc định | Nguồn cấu hình |
| --- | --- | --- | ---: | --- |
| **Admin** (`is_admin=True`) | `admin` | `123456` *(theo `.env.example`)* / `admin123` *(fallback `config.py`)* | `5.000.000 ₫` | `ADMIN_USERNAME`, `ADMIN_PASSWORD` trong [`.env.example`](../.env.example) và [`config.py`](../backend/app/config.py) |
| **User thường** | *(không seed sẵn)* | — | `0 ₫` khi đăng ký | Tạo qua `POST /api/auth/register` hoặc `/register` |

### 2.2 Danh sách 14 trạm sạc & 38 trụ mẫu tại Hà Nội

| # | Địa chỉ trạm (`address`) | `lat` | `lon` | Đơn giá (`price_per_hour`) | Mã trụ (`chargers`) | Số trụ |
| :---: | --- | :---: | :---: | ---: | --- | :---: |
| 1 | Trạm sạc Hồ Tây – 12 Thanh Niên, Tây Hồ, Hà Nội | `21.045500` | `105.823000` | `35.000 ₫` | `HT-01`, `HT-02`, `HT-03` | 3 |
| 2 | Trạm sạc Keangnam – Phạm Hùng, Nam Từ Liêm, Hà Nội | `21.017400` | `105.783900` | `40.000 ₫` | `KN-01`, `KN-02` | 2 |
| 3 | Trạm sạc Times City – 458 Minh Khai, Hai Bà Trưng, Hà Nội | `20.994900` | `105.868000` | `30.000 ₫` | `TC-01`, `TC-02`, `TC-03` | 3 |
| 4 | Trạm sạc Royal City – 72A Nguyễn Trãi, Thanh Xuân, Hà Nội | `20.997200` | `105.815600` | `25.000 ₫` | `RC-01`, `RC-02` | 2 |
| 5 | Trạm sạc Lotte Center – 54 Liễu Giai, Ba Đình, Hà Nội | `21.032200` | `105.812600` | `45.000 ₫` | `LC-01`, `LC-02`, `LC-03`, `LC-04` | 4 |
| 6 | Trạm sạc Vincom Bà Triệu – 191 Bà Triệu, Hai Bà Trưng, Hà Nội | `21.011400` | `105.849200` | `38.000 ₫` | `BT-01`, `BT-02` | 2 |
| 7 | Trạm sạc Aeon Mall Long Biên – 27 Cổ Linh, Long Biên, Hà Nội | `21.026800` | `105.897500` | `32.000 ₫` | `LB-01`, `LB-02`, `LB-03` | 3 |
| 8 | Trạm sạc Aeon Mall Hà Đông – Dương Nội, Hà Đông, Hà Nội | `20.990100` | `105.751800` | `30.000 ₫` | `HD-01`, `HD-02`, `HD-03` | 3 |
| 9 | Trạm sạc Cầu Giấy – 241 Xuân Thủy, Cầu Giấy, Hà Nội | `21.036500` | `105.782400` | `35.000 ₫` | `CG-01`, `CG-02` | 2 |
| 10 | Trạm sạc Mỹ Đình – 18 Lê Đức Thọ, Nam Từ Liêm, Hà Nội | `21.028900` | `105.764200` | `36.000 ₫` | `MD-01`, `MD-02`, `MD-03` | 3 |
| 11 | Trạm sạc Đống Đa – 2 Chùa Bộc, Đống Đa, Hà Nội | `21.007800` | `105.826800` | `33.000 ₫` | `DD-01`, `DD-02` | 2 |
| 12 | Trạm sạc Hoàn Kiếm – 23 Phan Chu Trinh, Hoàn Kiếm, Hà Nội | `21.023100` | `105.855900` | `50.000 ₫` | `HK-01`, `HK-02` | 2 |
| 13 | Trạm sạc Linh Đàm – KĐT Linh Đàm, Hoàng Mai, Hà Nội | `20.963400` | `105.827100` | `28.000 ₫` | `LD-01`, `LD-02`, `LD-03` | 3 |
| 14 | Trạm sạc Ocean Park – Đa Tốn, Gia Lâm, Hà Nội | `20.991200` | `105.943800` | `30.000 ₫` | `OP-01`, `OP-02`, `OP-03`, `OP-04` | 4 |

> Tất cả **38 trụ** thuộc 14 trạm đều khởi tạo với `status = "available"`.

---

## 3. Nguồn 2 — Fixture trong bộ kiểm thử tự động (`tests/smoke/test_csms_e2e.py`)

Bộ test tự động sử dụng các fixture và dữ liệu đầu vào cô lập sau:

| Fixture / Hàm | Dữ liệu tạo ra | Mục đích |
| --- | --- | --- |
| `base_url` | Khởi động Uvicorn trên `127.0.0.1:8011` (`CSMS_TEST_PORT`), `TICK_INTERVAL_SECONDS=2`, kết nối `DATABASE_URL` test | Cách ly cổng và giảm chu kỳ ticker khi kiểm thử |
| `admin_headers` | Đăng nhập tài khoản Admin (`ADMIN_USERNAME` / `ADMIN_PASSWORD`), trả JWT Bearer header | Dùng cho thao tác tạo trạm/trụ và kiểm tra quyền |
| `test_station_and_chargers` | Tạo 1 trạm riêng: `"Trạm Test Tự Động <hex6>, Hà Nội"`, `lat=21.0285`, `lon=105.8542`, `price_per_hour=36000` và 3 trụ `T-01`, `T-02`, `T-03` | Tránh xung đột trạng thái với 14 trạm seed |
| User ngẫu nhiên theo ca test | `user_<hex8>`, `resv_<hex8>`, mật khẩu `secret123` / `newpass123`, mức nạp ví `100.000` – `200.000` VND | Đảm bảo mỗi lần chạy `pytest` độc lập, không đụng UNIQUE `username` |
| Dữ liệu unit test `pricing.py` & `security.py` | Mốc `2026-12-13T10:00:00Z`, đơn giá `35000.00`, khoảng `1h` (`35000.00`), `30m` (`17500.00`), `20m` (`11666.67`), `0m`/`-5m` (`0.00`), `money("123.455")` → `123.46`, `session_id=99` | Xác minh làm tròn `ROUND_HALF_UP`, chuẩn hóa UTC và HMAC `guest_token` |

---

## 4. Nguồn 3 — Dữ liệu đầu vào kiểm thử biên & nghiệp vụ

### 4.1 Giá trị biên cho đặt chỗ & ví (`TopUpIn`, `ReservationCreateIn`)

| Trường hợp | Giá trị hợp lệ (Pass) | Giá trị biên từ chối (Error) |
| --- | --- | --- |
| **Tên đăng nhập (`RegisterIn`)** | `>= 3` và `<= 100` ký tự | `< 3` ký tự (`422`) hoặc trùng username (`409`) |
| **Mật khẩu (`RegisterIn` / `ChangePasswordIn`)** | `>= 6` và `<= 128` ký tự | `< 6` ký tự (`422`) |
| **Nạp ví (`TopUpIn`)** | Số nguyên `1` .. `100.000.000` VND | `<= 0` hoặc `> 100.000.000` (`422`) |
| **Thời lượng đặt trước** | `15 phút` (`MIN_RESERVATION_MINUTES`) .. `24 giờ` (`MAX_RESERVATION_HOURS`) | `14 phút` hoặc `24 giờ 1 phút` (`400`) |
| **Khoảng cách báo trước** | `start_time >= now + 60 phút` *(dung sai 5 giây trong service)* | `start_time = now + 30 phút` (`400`) |
| **Chặn khách vãng lai (`GUEST_BLOCK_MINUTES`)** | Cách lịch đặt sau `>= 15 phút` (ví dụ `16 phút`) | Còn `< 15 phút` tới `next_res.start_time` (ví dụ `10 phút` hoặc `14 phút`) |
| **Tìm kiếm không dấu (`?q=...`)** | `"ho tay"`, `"Hoàn Kiếm"`, `"HA DONG"` | Chuỗi không khớp địa chỉ nào → `[]` |

### 4.2 Khôi phục dữ liệu sạch giữa các đợt test

- **Với Docker Compose:** `docker compose down -v && docker compose up -d` để xóa volume `db_data` và chạy lại `seed_all()`.
- **Với môi trường pytest:** Do `test_station_and_chargers` và các username đều gắn hậu tố `uuid4().hex`, có thể chạy lặp lại nhiều lần trên cùng DB hoặc dùng DB riêng trên cổng `5433`.
