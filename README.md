# Charging Station Management System



### Database
1. Bảng User
Quản lý tài khoản và số dư để mô phỏng thanh toán phí sạc.

user_id (PK)

username: Tên đăng nhập.

hashed_password: Mật khẩu

balance: Số dư tiền trong ví.

is_admin: Định danh quản trị viên (True: Admin, False: User).

2. Bảng ChargingStation
Đại diện cho phần thân trụ vật lý.

station_id (PK)

station_name: Tên trụ hiển thị (VD: "Trạm sạc Vincom - Trụ 01").

location_name: Tên địa chỉ đặt trụ (dạng text hiển thị cho người dùng đọc).

latitude: Vĩ độ (kiểu số thập phân, dùng cho Map).

longitude: Kinh độ (kiểu số thập phân, dùng cho Map).


3. Bảng Connector
Đại diện cho súng sạc cụ thể gắn trên trụ.

connector_id (PK)

station_id (FK): Khóa ngoại tham chiếu đến bảng ChargingStation.

status: Trạng thái của súng (chỉ còn Available, Charging, Maintenance).

price_per_kwh: Đơn giá điện sạc.

4. Bảng Transaction
Lưu vết một phiên cắm sạc thực tế.

transaction_id (PK)

user_id (FK): Người thực hiện sạc.

connector_id (FK): Súng sạc được sử dụng.

start_time: Thời điểm bắt đầu phiên sạc.

end_time: Thời điểm kết thúc phiên sạc.

energy_consumed: Sản lượng điện tiêu thụ (kWh)

total_cost: Tổng tiền



---

## Backend (FastAPI + PostgreSQL + Redis)

### Chạy
```bash
cp .env.example .env          # chỉnh giá trị nếu cần
docker compose up --build     # db + redis + backend + frontend
```
- Web: http://localhost:8080 (nginx phục vụ SPA và proxy `/api` tới backend)
- API / Swagger: http://localhost:8000/docs
- Tài khoản admin mặc định: `admin` / `admin12345` (đổi trong `.env`)

Chạy local không Docker: `docker compose up db redis -d`, rồi
```bash
cd backend
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
pytest                         # test dùng SQLite + fakeredis
```
Khi khởi động backend tự tạo bảng, tạo admin (`ADMIN_USERNAME` / `ADMIN_PASSWORD`) và 3 trạm demo (`SEED_DEMO_DATA`).

### API (prefix `/api`, Swagger tại `/docs`)
| Nhóm | Endpoint |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login` (form OAuth2 → JWT), `POST /auth/logout` (thu hồi token qua Redis) |
| Users | `GET /users/me`, `POST /users/me/topup`; admin: `GET /users`, `POST /users/{id}/topup`, `PATCH /users/{id}` |
| Stations | `GET /stations` (lọc `q`, `lat`/`lng`/`radius_km`, `available_only`), `GET /stations/{id}`; admin: `POST`, `PATCH`, `DELETE`, `POST /stations/{id}/connectors` |
| Connectors | `GET /connectors/{id}`; admin: `PATCH` (giá / Available↔Maintenance), `DELETE` |
| Transactions | `POST /transactions/start`, `POST /transactions/{id}/stop`, `GET /transactions/me`, `GET /transactions/me/active`, `GET /transactions/{id}`; admin: `GET /transactions` |
| Admin | `GET /admin/stats` |
| Health | `GET /health` |

### Quy tắc nghiệp vụ
- Bắt đầu sạc: cần số dư > 0, súng `Available`, user không có phiên khác → súng chuyển `Charging`.
- Kết thúc: `energy_consumed = CHARGER_POWER_KW × thời gian × SIMULATION_SPEED / 3600`, `total_cost = energy × price_per_kwh`, trừ vào `balance`, súng về `Available`.
- Chống đua: khoá hàng (`SELECT … FOR UPDATE`) + unique index một phiên đang chạy cho mỗi súng / mỗi user.
- Không sửa/xoá súng đang sạc; không xoá trạm/súng đã có giao dịch.

## Frontend (React + TypeScript + Vite)

- Thư mục: `frontend/` — React 19, React Router, TanStack Query, Leaflet (bản đồ OpenStreetMap).
- Chạy dev: `cd frontend && npm install && npm run dev` (http://localhost:5173, tự proxy `/api` tới `localhost:8000`; đổi bằng biến `VITE_API_PROXY`).
- Build: `npm run build`.
- Tính năng người dùng: bản đồ + danh sách trạm (tìm kiếm, gần tôi, chỉ trạm trống), chi tiết trạm, bắt đầu/dừng sạc với số liệu realtime, lịch sử, ví/nạp tiền.
- Tính năng admin (`/admin`): thống kê, CRUD trạm & súng, quản lý người dùng (nạp tiền, cấp quyền), giao dịch (dừng phiên cưỡng bức).

