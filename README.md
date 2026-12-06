# CSMS – Hệ thống quản lý trạm sạc xe điện (giả lập)

Ứng dụng mô phỏng quản lý trạm sạc: bản đồ trạm, đặt trước khung giờ + đặt cọc, phiên sạc theo thời gian thực, thanh toán/hoàn tiền bằng VND và giao diện quản trị.

## Công nghệ

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2 (async) + asyncpg, Pydantic v2, `pwdlib[argon2]`, JWT (python-jose).
- **Database:** PostgreSQL 16, 6 bảng: `users`, `stations`, `chargers`, `reservations`, `sessions`, `payment`.
- **Frontend:** React 19 + TypeScript + Vite, Tailwind CSS v4, React Router, Leaflet + react-leaflet.
- **Hạ tầng:** Docker Compose gồm `db`, `backend`, `frontend` (nginx phục vụ SPA và proxy `/api`).

## Chạy dự án

```bash
docker compose up --build
```

| Thành phần | Địa chỉ |
| --- | --- |
| Giao diện | http://localhost:5174 |
| API + Swagger | http://localhost:8001/docs |
| PostgreSQL | localhost:5433 (db `csms`, user/pass `csms`) |

Backend tự tạo bảng và seed dữ liệu (idempotent) khi khởi động. Xoá dữ liệu: `docker compose down -v`.

### Tài khoản seed

| Vai trò | Username | Password | Số dư |
| --- | --- | --- | --- |
| Admin | `admin` | `admin123` | 5.000.000 ₫ |
| User | `user` | `user123` | 500.000 ₫ |

Trạm seed: Hồ Tây (35.000 ₫/h, 3 trụ), Keangnam (40.000 ₫/h, 2 trụ), Times City (30.000 ₫/h, 3 trụ), Royal City (25.000 ₫/h, 2 trụ).

### Chạy dev không Docker (tuỳ chọn)

```bash
# database
docker compose up -d db

# backend
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # DATABASE_URL trỏ tới localhost:5433
uvicorn app.main:app --reload --port 8001

# frontend
cd frontend/app
npm install
npm run dev            # proxy /api -> http://localhost:8001
```

## Quy tắc nghiệp vụ đã triển khai

- **Giá:** `amount = ROUND((end - start) / 3600 × price_per_hour, 2)`, đơn vị VND.
- **Đặt trước:** tối thiểu 15 phút, tối đa 24 giờ, không trùng khung giờ trên cùng trụ, trừ cọc ngay khi đặt.
- **Huỷ:** trước giờ bắt đầu ≥ 1 giờ hoàn 100% cọc, dưới 1 giờ hoàn 50%.
- **Khách vãng lai:** bị chặn nếu còn < 15 phút tới lượt đặt kế tiếp hoặc đang trong khung giờ giữ chỗ của người khác; không cần đăng nhập để sạc.
- **User:** bị chặn bắt đầu sạc nếu số dư < 1 giờ cước (trừ khi có lịch đặt của chính mình trên trụ đó).
- **Kết thúc sớm trong khung giờ đặt:** cọc thanh toán phần thực dùng, phần dư hoàn lại; trụ mở ngay.
- **Sạc quá giờ đặt:** phiên vẫn chạy (kể cả khi có lượt đặt sau), chỉ ngắt đúng `start_time` của lượt kế tiếp; phần vượt cọc trừ thêm vào ví.
- **Không đến:** quá `end_time` mà không có phiên sạc → mất 100% cọc.
- **Admin chuyển trụ offline:** trong một transaction — ngắt phiên (user được hoàn 100%, khách không bị tính tiền), hoàn 100% cọc các lịch `booked`, chặn mọi thao tác trên trụ.
- **Race condition:** thao tác đặt trước/bắt đầu/kết thúc/offline đều khoá `chargers` bằng `SELECT ... FOR UPDATE`.
- Background ticker chạy mỗi 5 giây để xử lý các mốc thời gian.

## Kiểm thử tay (checklist)

1. Đăng ký tài khoản mới → nạp 100.000 ₫ → số dư cập nhật ngay trên thanh điều hướng.
2. Đặt trước trụ trống 1 giờ → kiểm tra cọc bị trừ đúng bằng `giá × 1`. Đặt lại cùng khung giờ → nhận lỗi 409.
3. Huỷ lịch cách giờ bắt đầu > 1 giờ → hoàn 100%; cách < 1 giờ → hoàn 50%.
4. Khách vãng lai bắt đầu sạc trên trụ trống → phiên chạy, bấm kết thúc → có hoá đơn và bản ghi thanh toán.
5. Tạo lịch đặt của `user` bắt đầu sau 10 phút → khách vãng lai bấm "Bắt đầu sạc" trên trụ đó → bị từ chối kèm thông báo.
6. Trong khung giờ đặt, chủ lịch vào sạc được; người khác bị chặn.
7. Đặt lịch 03:00–04:00 và một lượt khác 04:15–05:00 (dùng dữ liệu thời gian thực hoặc chỉnh DB) → phiên sạc qua 04:00 vẫn chạy, đúng 04:15 bị ngắt.
8. Quá `end_time` không tới sạc → lịch chuyển `closed`, `refund_amount = 0`.
9. Admin đang có phiên sạc + lịch `booked` → bấm "Bảo trì" → phiên `completed` với `total_amount = 0`, mọi cọc hoàn 100%, trụ `offline`.
10. Admin thêm/sửa/xoá trạm, thêm/xoá trụ. Xoá trạm đã có lịch sử → bị chặn kèm hướng dẫn chuyển `offline`.

## Cấu trúc thư mục

```text
/
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py          # lifespan: create_all + seed + ticker
│       ├── config.py / database.py / security.py / deps.py
│       ├── models/          # 6 bảng theo AGENTS.md
│       ├── schemas/         # Pydantic v2
│       ├── routers/         # auth, wallet, stations, reservations, sessions, admin
│       ├── services/        # pricing, lookups, reservation, session, charger, ticker
│       └── seed.py
└── frontend/app/
    ├── Dockerfile / nginx.conf
    └── src/
        ├── api/             # client + types
        ├── components/      # Navbar, StationMap, ChargerCard, dialogs...
        ├── context/         # AuthContext
        ├── hooks/           # usePolling (5–10s)
        ├── lib/             # format, activeSession storage
        └── pages/           # MapPage, ProfilePage, AdminPage, Login/Register
```

## API chính

- `POST /api/auth/register|login`, `GET /api/auth/me`
- `POST /api/wallet/topup`, `GET /api/wallet/payments`
- `GET /api/stations?q=`, `GET /api/stations/{id}`
- `POST /api/reservations`, `GET /api/reservations/me`, `POST /api/reservations/{id}/cancel`
- `POST /api/sessions/start`, `POST /api/sessions/{id}/stop` (guest gửi header `X-Guest-Token`), `GET /api/sessions/active`, `GET /api/sessions/me`
- Admin: `/api/admin/overview`, CRUD `/api/admin/stations`, `/api/admin/chargers`, `POST /api/admin/chargers/{id}/status`, lịch sử `/api/admin/sessions|reservations|payments`
