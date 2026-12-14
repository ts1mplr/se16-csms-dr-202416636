# Khởi tạo Cơ sở dữ liệu & Tài khoản mẫu (DB + Account)

Tài liệu này mô tả cơ chế khởi tạo schema, migration, seed dữ liệu trạm sạc và danh sách tài khoản mẫu của hệ thống **CSMS**, khớp với [database-design.md](./database-design.md).

---

## 1. Kiến trúc khởi tạo & Migration

Hệ thống hỗ trợ 3 phương thức khởi tạo cơ sở dữ liệu PostgreSQL nhất quán:

| Thành phần | Vị trí | Mục đích |
| --- | --- | --- |
| **Auto-init khi chạy app** | [main.py](../backend/app/main.py), [db/session.py](../backend/app/db/session.py) | Khi `backend` khởi động trong `compose.yaml`, hàm `_init_database()` tự động tạo bảng (`Base.metadata.create_all`) và gọi `seed_all()` (idempotent). |
| **Alembic Migration** | [alembic.ini](../backend/alembic.ini), [alembic/env.py](../backend/alembic/env.py), [0001_initial_schema.py](../backend/alembic/versions/0001_initial_schema.py) | Quản lý phiên bản schema chính thức cho PostgreSQL qua `asyncpg` (tạo 6 bảng, PK/FK, `ck_users_balance_integer`, `uq_charger_station_code`, `UNIQUE(session_id)` và 3 index). |
| **SQL DDL thuần** | [init.sql](../backend/db/init.sql) | Script SQL chuẩn PostgreSQL (`CREATE TABLE IF NOT EXISTS` / `CREATE INDEX IF NOT EXISTS`) để khởi tạo trực tiếp bằng `psql` hoặc đối chiếu schema. |
| **CLI Seed & Init** | [init_db.py](../backend/app/init_db.py), [seed.py](../backend/app/seed.py) | Chạy độc lập `python -m app.init_db` để tạo bảng và seed tài khoản + trạm sạc mà không cần khởi động server web. |

### Lệnh thực thi phổ biến

* **Chạy bằng Docker Compose (khuyên dùng):**
  ```powershell
  Copy-Item .env.example .env
  docker compose up --build -d
  ```
* **Chạy Alembic migration thủ công (trong thư mục `backend/`):**
  ```powershell
  alembic upgrade head
  ```
* **Chạy script khởi tạo & seed độc lập (trong thư mục `backend/`):**
  ```powershell
  python -m app.init_db
  ```
* **Chạy script SQL DDL trực tiếp trên PostgreSQL:**
  ```powershell
  psql "$DATABASE_URL" -f backend/db/init.sql
  ```

---

## 2. Danh sách tài khoản mẫu (`users`)

Theo thiết kế tối giản 6 bảng tại [database-design.md](./database-design.md), bảng `users` phân quyền bằng cột `is_admin` (`BOOLEAN`). Hệ thống phục vụ 2 vai trò có tài khoản (`Admin`, `User`) và đối tượng `Khách vãng lai` không cần tài khoản (`user_id = NULL`). *(Lưu ý: Schema hiện tại không tách vai trò `Staff` riêng.)*

Các tài khoản được seed **idempotent** trong [seed.py](../backend/app/seed.py) (theo cấu hình mặc định của [.env.example](../.env.example)):

| STT | Username | Mật khẩu mặc định | `is_admin` | Số dư khởi tạo (VND) | Biến môi trường cấu hình | Vai trò sử dụng |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `admin` | `123456` | `true` | `5,000,000` | `ADMIN_USERNAME`, `ADMIN_PASSWORD` | Quản trị viên: quản lý trạm/trụ, bật/tắt `offline`, xem tổng quan & lịch sử hệ thống. |
| 2 | `user` | `123456` | `false` | `1,000,000` | `DEMO_USERNAME`, `DEMO_PASSWORD` | Người dùng chuẩn: test đặt trước, đặt cọc, hủy lịch, sạc xe, nạp ví giả lập. |
| 3 | `user2` | `123456` | `false` | `500,000` | *(theo `DEMO_PASSWORD`)* | Người dùng phụ: test kịch bản nhiều user đặt nối tiếp hoặc tranh chấp đồng thời (`EB-06`, `EB-07`). |
| — | *(Khách vãng lai)* | *(Không cần)* | — | — | — | Bắt đầu sạc trực tiếp không đăng nhập (`sessions.user_id = NULL`), dùng `X-Guest-Token`. |

> **Bảo mật:** Toàn bộ mật khẩu được băm bằng thuật toán **Argon2** (`pwdlib[argon2]`) trước khi lưu vào `users.password_hash`.

---

## 3. Dữ liệu trạm sạc & trụ sạc mẫu (`stations`, `chargers`)

Hàm `seed_all()` tạo sẵn **14 trạm sạc** tại Hà Nội với tổng cộng **39 trụ sạc** đều ở trạng thái khởi tạo `'available'`:

| STT | Địa chỉ trạm (`stations.address`) | Tọa độ (`lat`, `lon`) | Đơn giá (`VND/giờ`) | Mã trụ (`chargers.code`) |
| --- | --- | --- | --- | --- |
| 1 | Trạm sạc Hồ Tây – 12 Thanh Niên, Tây Hồ, Hà Nội | `21.045500, 105.823000` | `35,000` | `HT-01`, `HT-02`, `HT-03` |
| 2 | Trạm sạc Keangnam – Phạm Hùng, Nam Từ Liêm, Hà Nội | `21.017400, 105.783900` | `40,000` | `KN-01`, `KN-02` |
| 3 | Trạm sạc Times City – 458 Minh Khai, Hai Bà Trưng, Hà Nội | `20.994900, 105.868000` | `30,000` | `TC-01`, `TC-02`, `TC-03` |
| 4 | Trạm sạc Royal City – 72A Nguyễn Trãi, Thanh Xuân, Hà Nội | `20.997200, 105.815600` | `25,000` | `RC-01`, `RC-02` |
| 5 | Trạm sạc Lotte Center – 54 Liễu Giai, Ba Đình, Hà Nội | `21.032200, 105.812600` | `45,000` | `LC-01`, `LC-02`, `LC-03`, `LC-04` |
| 6 | Trạm sạc Vincom Bà Triệu – 191 Bà Triệu, Hai Bà Trưng, Hà Nội | `21.011400, 105.849200` | `38,000` | `BT-01`, `BT-02` |
| 7 | Trạm sạc Aeon Mall Long Biên – 27 Cổ Linh, Long Biên, Hà Nội | `21.026800, 105.897500` | `32,000` | `LB-01`, `LB-02`, `LB-03` |
| 8 | Trạm sạc Aeon Mall Hà Đông – Dương Nội, Hà Đông, Hà Nội | `20.990100, 105.751800` | `30,000` | `HD-01`, `HD-02`, `HD-03` |
| 9 | Trạm sạc Cầu Giấy – 241 Xuân Thủy, Cầu Giấy, Hà Nội | `21.036500, 105.782400` | `35,000` | `CG-01`, `CG-02` |
| 10 | Trạm sạc Mỹ Đình – 18 Lê Đức Thọ, Nam Từ Liêm, Hà Nội | `21.028900, 105.764200` | `36,000` | `MD-01`, `MD-02`, `MD-03` |
| 11 | Trạm sạc Đống Đa – 2 Chùa Bộc, Đống Đa, Hà Nội | `21.007800, 105.826800` | `33,000` | `DD-01`, `DD-02` |
| 12 | Trạm sạc Hoàn Kiếm – 23 Phan Chu Trinh, Hoàn Kiếm, Hà Nội | `21.023100, 105.855900` | `50,000` | `HK-01`, `HK-02` |
| 13 | Trạm sạc Linh Đàm – KĐT Linh Đàm, Hoàng Mai, Hà Nội | `20.963400, 105.827100` | `28,000` | `LD-01`, `LD-02`, `LD-03` |
| 14 | Trạm sạc Ocean Park – Đa Tốn, Gia Lâm, Hà Nội | `20.991200, 105.943800` | `30,000` | `OP-01`, `OP-02`, `OP-03`, `OP-04` |
