ĐẶC TẢ BACKEND – HỆ THỐNG QUẢN LÝ TRẠM SẠC XE ĐIỆN (MÔ PHỎNG)

Phiên bản: 2.0
Ngôn ngữ: Tiếng Việt
Đối tượng: Coding Agent

1. TECH STACK
Thành phần	Công nghệ
Backend Framework	FastAPI
Programming Language	Python 3.12+
ORM	SQLAlchemy 2.x Async
Database	PostgreSQL
Database Driver	asyncpg
Migration	Alembic
Password Hashing	pwdlib[argon2]
Authentication	JWT
Background Jobs	ARQ
Message Broker / Job Queue	Redis
Data Validation	Pydantic v2
ASGI Server	Uvicorn
Testing	Pytest + pytest-asyncio
API Documentation	FastAPI OpenAPI
1.1. Nguyên tắc kiến trúc

Sử dụng kiến trúc Modular Monolith.

Không chia thành microservices.

Toàn bộ nghiệp vụ được xử lý trong một backend FastAPI, chia thành các module độc lập.

Không tích hợp:

OCPP.
Thiết bị sạc vật lý.
Giao thức điều khiển phần cứng.
Cổng thanh toán thực tế.
Hệ thống thông báo riêng.
Hệ thống bảo trì riêng.
2. DATABASE DESIGN TỐI GIẢN

Sử dụng tổng cộng 6 bảng chính:

Bảng	Chức năng
users	Người dùng và số dư
stations	Trạm sạc
chargers	Trụ sạc
reservations	Đặt trước
charging_sessions	Phiên sạc
transactions	Lịch sử biến động số dư

Không tạo thêm các bảng:

maintenance_records
notifications
wallet_transactions
time_slots
payment_methods
charging_logs

Lý do:

Bảo trì được biểu diễn trực tiếp bằng trạng thái MAINTENANCE của charger.
Thông báo có thể trả trực tiếp từ API hoặc frontend tự xử lý.
transactions thay thế wallet_transactions.
Lịch trống được tính từ reservations và charging_sessions.
Không cần lưu phương thức thanh toán vì chỉ sử dụng ví giả lập.
3. DATABASE SCHEMA

Tất cả bảng sử dụng:

Primary key: BIGINT.
Foreign key rõ ràng.
created_at: TIMESTAMP WITH TIME ZONE.
updated_at: TIMESTAMP WITH TIME ZONE khi cần.
Tiền tệ: NUMERIC(15,2).
Thời gian: UTC.
3.1. users
Field	SQLAlchemy Type	Constraint	Mô tả
id	BigInteger	PK	ID
name	String(100)	NOT NULL	Họ tên
email	String(255)	UNIQUE, NOT NULL	Email
phone	String(20)	NULL	Số điện thoại
hashed_password	String(255)	NOT NULL	Mật khẩu đã hash
balance	Numeric(15,2)	NOT NULL, DEFAULT 0	Số dư
role	Enum/String(20)	NOT NULL	CUSTOMER / ADMIN
status	Enum/String(20)	NOT NULL	ACTIVE / BLOCKED
created_at	DateTime(timezone=True)	NOT NULL	Ngày tạo
updated_at	DateTime(timezone=True)	NOT NULL	Ngày cập nhật

Quy tắc:

Password sử dụng Argon2.
Không trả hashed_password trong response.
User mặc định có role CUSTOMER.
Không cho phép user tự thay đổi role.
Balance không được thay đổi trực tiếp từ API cập nhật thông tin cá nhân.
Mọi biến động balance phải đi kèm một transaction.
3.2. stations
Field	SQLAlchemy Type	Constraint	Mô tả
id	BigInteger	PK	ID trạm
name	String(150)	NOT NULL	Tên trạm
address	Text	NOT NULL	Địa chỉ
latitude	Numeric(10,7)	NULL	Vĩ độ
longitude	Numeric(10,7)	NULL	Kinh độ
status	String(20)	NOT NULL	ACTIVE / INACTIVE
created_at	DateTime(timezone=True)	NOT NULL	Ngày tạo
updated_at	DateTime(timezone=True)	NOT NULL	Ngày cập nhật

Một station có nhiều charger.

3.3. chargers
Field	SQLAlchemy Type	Constraint	Mô tả
id	BigInteger	PK	ID trụ
station_id	BigInteger	FK, NOT NULL	Trạm sở hữu
name	String(100)	NOT NULL	Tên trụ
power	Numeric(8,2)	NOT NULL	Công suất kW
connector_type	String(50)	NOT NULL	Loại đầu sạc
price_per_hour	Numeric(15,2)	NOT NULL	Giá mỗi giờ
status	String(20)	NOT NULL	Trạng thái
created_at	DateTime(timezone=True)	NOT NULL	Ngày tạo
updated_at	DateTime(timezone=True)	NOT NULL	Ngày cập nhật

Các trạng thái:

FREE
RESERVED
CHARGING
MAINTENANCE

Bảo trì:

Khi bắt đầu bảo trì, chuyển status thành MAINTENANCE.
Không cho phép đặt trước hoặc bắt đầu sạc.
Khi kết thúc bảo trì, tính lại trạng thái từ reservation và charging session.
Không cần maintenance_records.
3.4. reservations
Field	SQLAlchemy Type	Constraint	Mô tả
id	BigInteger	PK	ID
user_id	BigInteger	FK, NOT NULL	Người đặt
charger_id	BigInteger	FK, NOT NULL	Trụ được đặt
start_time	DateTime(timezone=True)	NOT NULL	Bắt đầu dự kiến
end_time	DateTime(timezone=True)	NOT NULL	Kết thúc dự kiến
price_per_hour	Numeric(15,2)	NOT NULL	Giá tại thời điểm đặt
deposit_amount	Numeric(15,2)	NOT NULL	Tiền cọc
actual_start_time	DateTime(timezone=True)	NULL	Bắt đầu thực tế
actual_end_time	DateTime(timezone=True)	NULL	Kết thúc thực tế
actual_cost	Numeric(15,2)	NOT NULL, DEFAULT 0	Chi phí thực tế
refunded_amount	Numeric(15,2)	NOT NULL, DEFAULT 0	Tiền hoàn
additional_amount	Numeric(15,2)	NOT NULL, DEFAULT 0	Tiền thu thêm
status	String(30)	NOT NULL	Trạng thái
created_at	DateTime(timezone=True)	NOT NULL	Ngày tạo
updated_at	DateTime(timezone=True)	NOT NULL	Ngày cập nhật

Các trạng thái:

CONFIRMED
IN_PROGRESS
COMPLETED
CANCELLED
NO_SHOW
INTERRUPTED

Không cần PENDING nếu toàn bộ thao tác tạo reservation và trừ tiền được thực hiện trong cùng một transaction database.

Nếu transaction thất bại, reservation không được tạo.

Lưu ý: Không cần trường reserved_hours vì có thể tính từ start_time và end_time.

3.5. charging_sessions
Field	SQLAlchemy Type	Constraint	Mô tả
id	BigInteger	PK	ID phiên sạc
user_id	BigInteger	FK, NOT NULL	Người sạc
charger_id	BigInteger	FK, NOT NULL	Trụ sạc
reservation_id	BigInteger	FK, UNIQUE, NULL	Reservation liên quan
start_time	DateTime(timezone=True)	NOT NULL	Thời gian bắt đầu
end_time	DateTime(timezone=True)	NULL	Thời gian kết thúc
duration_minutes	Integer	NOT NULL, DEFAULT 0	Thời lượng
price_per_hour	Numeric(15,2)	NOT NULL	Giá tại thời điểm sạc
total_cost	Numeric(15,2)	NOT NULL, DEFAULT 0	Tổng tiền
energy_consumed	Numeric(12,3)	NOT NULL, DEFAULT 0	Điện năng mô phỏng
stop_reason	String(50)	NULL	Lý do dừng
status	String(20)	NOT NULL	ACTIVE / COMPLETED

reservation_id:

NULL: Khách vãng lai.
Có giá trị: Khách sử dụng reservation.

Các stop_reason:

USER_STOPPED
RESERVATION_START
ADMIN_STOPPED

Một reservation chỉ được liên kết với tối đa một charging session.

Một charger chỉ được có tối đa một charging session ACTIVE.

Cần tạo partial unique index:

sql
CREATE UNIQUE INDEX uq_active_session_per_charger
ON charging_sessions (charger_id)
WHERE status = 'ACTIVE';

3.6. transactions

Một bảng duy nhất quản lý toàn bộ biến động số dư.

Field	SQLAlchemy Type	Constraint	Mô tả
id	BigInteger	PK	ID
user_id	BigInteger	FK, NOT NULL	Người dùng
reservation_id	BigInteger	FK, NULL	Reservation liên quan
charging_session_id	BigInteger	FK, NULL	Session liên quan
type	String(30)	NOT NULL	Loại giao dịch
amount	Numeric(15,2)	NOT NULL	Số tiền
balance_before	Numeric(15,2)	NOT NULL	Số dư trước
balance_after	Numeric(15,2)	NOT NULL	Số dư sau
idempotency_key	String(100)	UNIQUE, NOT NULL	Chống xử lý trùng
description	Text	NULL	Mô tả
created_at	DateTime(timezone=True)	NOT NULL	Thời gian

Các type:

TOP_UP
RESERVATION_DEPOSIT
RESERVATION_REFUND
CHARGING_PAYMENT
ADDITIONAL_CHARGE
CANCELLATION_REFUND
ADMIN_ADJUSTMENT

Quy ước amount:

Số dương: Cộng tiền.
Số âm: Trừ tiền.

Ví dụ:

Type	Amount
TOP_UP	+100000
RESERVATION_DEPOSIT	-20000
RESERVATION_REFUND	+10000
CHARGING_PAYMENT	-10000
ADDITIONAL_CHARGE	-10000

Không được xóa transaction đã phát sinh.

4. DATABASE RELATIONSHIPS
text
User
 ├── Reservation
 ├── ChargingSession
 └── Transaction

Station
 └── Charger
      ├── Reservation
      └── ChargingSession

Reservation
 ├── ChargingSession (0 hoặc 1)
 └── Transaction

ChargingSession
 └── Transaction


Các relationship trong SQLAlchemy cần hỗ trợ async loading.

Không sử dụng lazy loading đồng bộ gây lỗi MissingGreenlet.

Ưu tiên selectinload hoặc explicit queries.

5. DATABASE INDEX VÀ CONSTRAINT

Bắt buộc triển khai:

Users
UNIQUE(email)
Chargers
INDEX(station_id)
INDEX(status)
Reservations
INDEX(user_id)
INDEX(charger_id, start_time, end_time)
INDEX(status, start_time)

Không cho phép hai reservation đang có hiệu lực bị overlap trên cùng một charger.

Sử dụng PostgreSQL exclusion constraint trên khoảng thời gian [start_time, end_time) với điều kiện status thuộc:

CONFIRMED
IN_PROGRESS

Có thể sử dụng btree_gist extension.

Ví dụ:

sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE reservations
ADD CONSTRAINT no_overlapping_reservations
EXCLUDE USING gist (
    charger_id WITH =,
    tstzrange(start_time, end_time, '[)') WITH &&
)
WHERE (status IN ('CONFIRMED', 'IN_PROGRESS'));


Khoảng [) cho phép reservation kết thúc đúng lúc reservation tiếp theo bắt đầu.

Charging Sessions
INDEX(user_id)
INDEX(charger_id)
INDEX(status)
INDEX(start_time)
UNIQUE(reservation_id) khi reservation_id IS NOT NULL.
Partial unique index cho session ACTIVE trên mỗi charger.
Transactions
INDEX(user_id, created_at)
UNIQUE(idempotency_key)
6. AUTHENTICATION

Sử dụng:

FastAPI OAuth2 Password Bearer.
JWT access token.
pwdlib[argon2].

Cài đặt:

bash
pip install "pwdlib[argon2]" PyJWT


Password hashing:

python
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

hashed_password = password_hash.hash(password)

is_valid = password_hash.verify(
    password,
    hashed_password
)


Không lưu password gốc.

JWT chứa:

sub: user_id
role
exp

Không lưu thông tin nhạy cảm trong JWT.

7. MODULE API
7.1. Authentication
Method	Endpoint	Chức năng
POST	/api/auth/register	Đăng ký
POST	/api/auth/login	Đăng nhập
GET	/api/auth/me	Thông tin hiện tại
7.2. Users
Method	Endpoint	Chức năng
GET	/api/users/me	Hồ sơ
PATCH	/api/users/me	Cập nhật hồ sơ
GET	/api/users/me/balance	Số dư
GET	/api/users/me/transactions	Lịch sử giao dịch
GET	/api/users/me/reservations	Lịch sử đặt
GET	/api/users/me/sessions	Lịch sử sạc
7.3. Wallet
Method	Endpoint	Chức năng
POST	/api/wallet/top-up	Nạp tiền giả lập
GET	/api/wallet	Xem ví
GET	/api/wallet/transactions	Lịch sử ví
7.4. Stations
Method	Endpoint	Chức năng
GET	/api/stations	Danh sách trạm
GET	/api/stations/{id}	Chi tiết
POST	/api/stations	Tạo trạm
PATCH	/api/stations/{id}	Cập nhật
DELETE	/api/stations/{id}	Xóa
7.5. Chargers
Method	Endpoint	Chức năng
GET	/api/chargers	Danh sách trụ
GET	/api/chargers/{id}	Chi tiết
GET	/api/chargers/{id}/availability	Lịch trống
POST	/api/chargers	Tạo trụ
PATCH	/api/chargers/{id}	Cập nhật
PATCH	/api/chargers/{id}/status	Cập nhật trạng thái
7.6. Reservations
Method	Endpoint	Chức năng
POST	/api/reservations	Đặt trước
GET	/api/reservations	Danh sách của user
GET	/api/reservations/{id}	Chi tiết
POST	/api/reservations/{id}/cancel	Hủy đặt trước
7.7. Charging Sessions
Method	Endpoint	Chức năng
POST	/api/charging-sessions/start	Bắt đầu sạc
POST	/api/charging-sessions/{id}/stop	Kết thúc sạc
GET	/api/charging-sessions	Danh sách phiên sạc
GET	/api/charging-sessions/{id}	Chi tiết
7.8. Admin
Method	Endpoint	Chức năng
GET	/api/admin/dashboard	Tổng quan
GET	/api/admin/users	Danh sách user
PATCH	/api/admin/users/{id}/status	Khóa tài khoản
GET	/api/admin/revenue	Doanh thu
GET	/api/admin/transactions	Tất cả giao dịch
GET	/api/admin/reservations	Tất cả reservation
GET	/api/admin/sessions	Tất cả session
8. BUSINESS LOGIC: RESERVATION
8.1. Tạo reservation

Request:

json
{
  "charger_id": 1,
  "start_time": "2026-12-05T08:00:00Z",
  "end_time": "2026-12-05T09:00:00Z"
}


Quy trình:

Kiểm tra người dùng.
Kiểm tra thời gian.
Kiểm tra charger.
Kiểm tra station ACTIVE.
Kiểm tra charger không MAINTENANCE.
Kiểm tra overlap.
Khóa bản ghi user và charger khi cần.
Đọc giá sạc hiện tại.
Tính tiền cọc.
Kiểm tra balance.
Trừ tiền.
Tạo reservation.
Tạo transaction.
Đưa reservation vào Redis queue.
Commit database.

Công thức:

text
duration_hours = (end_time - start_time) / 3600

deposit_amount = duration_hours * price_per_hour


Backend tự lấy giá từ database.

Không tin tưởng amount do frontend truyền lên.

8.2. Hủy reservation
Chỉ chủ reservation hoặc ADMIN được hủy.
Chỉ hủy khi chưa bắt đầu.
Hoàn lại tiền cọc theo chính sách.
Chuyển trạng thái CANCELLED.
Hủy background job tương ứng nếu có thể.
Job cũ nếu vẫn chạy phải kiểm tra trạng thái trước khi xử lý.
9. BUSINESS LOGIC: CHARGING SESSION
9.1. Khách vãng lai

Request:

json
{
  "charger_id": 1
}


Quy trình:

Kiểm tra charger FREE.
Kiểm tra không có session ACTIVE.
Kiểm tra không có reservation đang đến hạn.
Kiểm tra số dư đủ điều kiện.
Kiểm tra lịch reservation tiếp theo.
Tạo session.
Chuyển charger thành CHARGING.

Không cần reservation_id.

9.2. Khách có reservation

Request:

json
{
  "charger_id": 1,
  "reservation_id": 10
}


Quy trình:

Kiểm tra reservation thuộc user.
Kiểm tra reservation CONFIRMED.
Kiểm tra thời gian check-in hợp lệ.
Kiểm tra charger.
Tạo charging session.
Chuyển reservation thành IN_PROGRESS.
Chuyển charger thành CHARGING.

Không cho phép khách sử dụng reservation của người khác.

9.3. Kết thúc phiên sạc

Khi khách chủ động kết thúc:

Khóa charging session.
Kiểm tra ACTIVE.
Ghi end_time.
Tính duration.
Tính actual_cost.
Thanh toán hoặc hoàn tiền.
Cập nhật session COMPLETED.
Cập nhật reservation nếu có.
Tính lại trạng thái charger.
Commit.

Công thức:

text
duration_minutes = elapsed_seconds / 60

actual_cost = duration_minutes / 60 * price_per_hour


Điện năng mô phỏng:

text
energy_consumed = power * duration_minutes / 60


Không sử dụng giá hiện tại của charger để tính tiền phiên cũ. Luôn dùng price_per_hour đã snapshot trong session.

10. CHÍNH SÁCH THANH TOÁN
10.1. Khách đặt trước

Ví dụ:

Giá: 20.000đ/giờ.
Đặt trước: 1 giờ.
Cọc: 20.000đ.
Sạc thực tế: 30 phút.
Chi phí: 10.000đ.
Hoàn: 10.000đ.
text
refund = max(0, deposit - actual_cost)

additional = max(0, actual_cost - deposit)

10.2. Khách sạc quá giờ

Ví dụ:

Đặt 1 giờ.
Cọc 20.000đ.
Sạc thực tế 90 phút.
Chi phí 30.000đ.
Thu thêm 10.000đ.

Nếu không đủ tiền để thanh toán phần phát sinh:

Không tạo số dư âm.
Không được bỏ qua khoản nợ.
Ghi nhận phần tiền chưa thu được trong trạng thái xử lý phù hợp của nghiệp vụ.

Để giữ database tối giản, phiên bản đầu nên yêu cầu user có đủ số dư dự phòng khi bắt đầu sạc đặt trước, hoặc cấu hình chính sách giới hạn số tiền sạc thêm.

10.3. Khách vãng lai
Không cần đặt cọc.
Kiểm tra số dư trước khi bắt đầu.
Tính tiền khi kết thúc.
Trừ tiền một lần.
Ghi transaction.

Không cho phép frontend tự cập nhật balance.

11. BACKGROUND JOBS: REDIS + ARQ

Sử dụng ARQ để xử lý các tác vụ chạy nền.

Cài đặt:

bash
pip install arq redis


Redis được dùng làm queue và lưu trữ thông tin job.

Không dùng Redis làm nguồn dữ liệu chính cho reservation hoặc charging session.

PostgreSQL luôn là nguồn dữ liệu chính.

11.1. Các background jobs
Job	Nhiệm vụ
start_reservation	Xử lý khi reservation bắt đầu
expire_reservation	Xử lý reservation quá hạn
stop_charging_session	Tự động ngắt phiên sạc
sync_charger_status	Đồng bộ trạng thái trụ
recover_pending_jobs	Khôi phục các job bị bỏ lỡ
11.2. Tạo job khi reservation được xác nhận

Sau khi tạo reservation thành công:

python
await redis.enqueue_job(
    "start_reservation",
    reservation_id,
    _defer_until=start_time,
    _job_id=f"reservation:{reservation_id}:start",
)


Tên hàm và cấu hình chính xác phải tuân theo phiên bản ARQ được cài đặt.

Không enqueue job trước khi transaction database commit thành công.

Nếu Redis gặp sự cố sau khi commit:

Reservation vẫn được lưu.
Recovery worker phải tìm và enqueue lại các reservation chưa được xử lý.
11.3. Logic start_reservation
text
FUNCTION start_reservation(reservation_id):

    1. Load reservation.

    2. Lock reservation and charger.

    3. Check status = CONFIRMED.

    4. Check current time >= start_time.

    5. Find ACTIVE charging session on charger.

    6. If exists:
         Stop the active session.
         Calculate actual cost.
         Settle payment/refund.
         Mark session COMPLETED.

    7. Check reservation is still valid.

    8. Update charger status = RESERVED.

    9. Commit transaction.


Job phải idempotent.

Nếu job được chạy hai lần thì không được:

Ngắt phiên sạc hai lần.
Trừ tiền hai lần.
Hoàn tiền hai lần.
Tạo transaction trùng.
11.4. Phục hồi job

Khi backend hoặc worker khởi động lại:

Tìm các reservation:

sql
SELECT id
FROM reservations
WHERE status = 'CONFIRMED'
  AND start_time <= NOW();


Với từng reservation:

Nếu đã đến giờ: enqueue xử lý ngay.
Nếu chưa đến giờ: enqueue theo thời điểm bắt đầu.

Đồng thời kiểm tra charging session ACTIVE để đối soát.

Có thể chạy recovery job định kỳ.

12. QUY TẮC TRẠNG THÁI CHARGER
Sự kiện	Trạng thái
Trụ không có hoạt động hoặc reservation sắp tới	FREE
Có reservation đang đến hạn	RESERVED
Bắt đầu sạc	CHARGING
Kết thúc sạc, chưa có reservation tiếp theo	FREE
Kết thúc sạc, có reservation tiếp theo	RESERVED
Bắt đầu bảo trì	MAINTENANCE
Kết thúc bảo trì	Tính lại FREE / RESERVED

Lưu ý:

Không chuyển trụ sang RESERVED ngay khi có một reservation trong tương lai xa.

Ví dụ:

Hiện tại: 08:00.
Reservation: 10:00–11:00.
Trụ vẫn có thể FREE hoặc CHARGING trước 10:00.
Khi đến 10:00 mới chuyển sang RESERVED nếu chưa có khách bắt đầu sạc.

Trạng thái RESERVED mang ý nghĩa trụ đang được giữ tại thời điểm hiện tại, không phải có bất kỳ reservation tương lai nào.

13. QUY TẮC TỰ ĐỘNG NGẮT SẠC

Đây là nghiệp vụ quan trọng nhất.

Mọi charging session ACTIVE phải kết thúc khi đến thời điểm bắt đầu reservation tiếp theo trên cùng charger.

Ví dụ:

text
08:00 - Khách A bắt đầu sạc vãng lai.

09:00 - Reservation của khách B bắt đầu.

09:00 - Backend tự động kết thúc phiên sạc A.

09:00 - Charger chuyển thành RESERVED.

09:00 - Khách B được phép bắt đầu sạc.


Áp dụng với mọi loại phiên sạc.

Không phân biệt khách vãng lai hay khách có reservation.

Không ngắt trước thời điểm reservation.

Không cần kết nối phần cứng.

Việc ngắt chỉ là cập nhật database và xử lý thanh toán.

Nếu reservation tiếp theo bắt đầu đúng thời điểm kết thúc reservation hiện tại, phải xử lý tuần tự và không tạo trạng thái trung gian sai lệch.

14. CẤU TRÚC PROJECT
text
app/
├── main.py
│
├── core/
│   ├── config.py
│   ├── security.py
│   ├── database.py
│   ├── redis.py
│   ├── dependencies.py
│   └── exceptions.py
│
├── models/
│   ├── user.py
│   ├── station.py
│   ├── charger.py
│   ├── reservation.py
│   ├── charging_session.py
│   └── transaction.py
│
├── schemas/
│   ├── auth.py
│   ├── user.py
│   ├── station.py
│   ├── charger.py
│   ├── reservation.py
│   ├── charging_session.py
│   └── transaction.py
│
├── api/
│   ├── router.py
│   └── endpoints/
│       ├── auth.py
│       ├── users.py
│       ├── wallet.py
│       ├── stations.py
│       ├── chargers.py
│       ├── reservations.py
│       ├── charging_sessions.py
│       └── admin.py
│
├── services/
│   ├── auth_service.py
│   ├── wallet_service.py
│   ├── station_service.py
│   ├── charger_service.py
│   ├── reservation_service.py
│   └── charging_service.py
│
├── workers/
│   ├── worker.py
│   ├── reservation_jobs.py
│   ├── charging_jobs.py
│   └── recovery_jobs.py
│
└── utils/
    ├── datetime.py
    └── pricing.py

alembic/
├── versions/
└── env.py

tests/
├── test_auth.py
├── test_wallet.py
├── test_reservations.py
├── test_charging.py
└── test_background_jobs.py

.env
requirements.txt

15. CẤU HÌNH ENVIRONMENT
env
APP_NAME=EV Charging Simulation
APP_ENV=development
DEBUG=true

DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/ev_charging

REDIS_URL=redis://localhost:6379/0

JWT_SECRET_KEY=change-this-secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

DEFAULT_TIMEZONE=Asia/Ho_Chi_Minh


Không commit .env lên Git.

16. TEST CASE BẮT BUỘC
Authentication
Đăng ký.
Đăng nhập.
Hash Argon2.
Xác thực JWT.
Phân quyền ADMIN/CUSTOMER.
Wallet
Nạp tiền.
Trừ tiền.
Hoàn tiền.
Thu thêm tiền.
Không trừ tiền hai lần.
Không hoàn tiền hai lần.
Không âm balance.
Reservation
Đặt trước thành công.
Không đủ tiền.
Đặt trùng.
Hủy đặt.
Hoàn cọc.
Không đặt trụ bảo trì.
Charging
Khách vãng lai bắt đầu sạc.
Khách có reservation bắt đầu sạc.
Kết thúc thủ công.
Tính tiền.
Hoàn tiền khi sạc sớm.
Thu thêm khi sạc quá giờ.
Background Jobs
Job chạy đúng thời gian.
Job tự động ngắt khách vãng lai.
Job tự động ngắt khách có reservation.
Không xử lý job hai lần.
Worker khởi động lại.
Recovery job hoạt động.
Redis mất kết nối và phục hồi.
Concurrency
Hai người đặt cùng trụ cùng thời điểm.
Hai người bắt đầu sạc cùng trụ.
Hai request kết thúc cùng một session.
Hủy reservation đồng thời với job bắt đầu.
Bắt đầu sạc đồng thời với reservation đến hạn.
17. THỨ TỰ TRIỂN KHAI
Khởi tạo FastAPI project.
Cấu hình SQLAlchemy Async.
Cấu hình PostgreSQL.
Cấu hình Alembic.
Tạo 6 bảng database.
Tạo các relationship và index.
Authentication với pwdlib[argon2].
User management.
Station management.
Charger management.
Wallet và transactions.
Reservation management.
Charging session management.
Billing và refund.
Redis connection.
ARQ worker.
Reservation scheduling.
Automatic charging interruption.
Recovery jobs.
Admin APIs.
Integration tests.
18. CHỈ THỊ CHO CODING AGENT

Trước khi triển khai:

Kiểm tra repository hiện tại.
Kiểm tra framework và các dependency đã có.
Không phá vỡ cấu trúc frontend.
Không tự ý thay đổi API contract đang được frontend sử dụng nếu chưa kiểm tra.
Nếu repository đã có database, tạo migration thay vì xóa database.
Không tạo bảng maintenance_records.
Không tạo bảng notifications.
Không tạo bảng wallet_transactions.
Không triển khai OCPP.
Không tích hợp phần cứng.
Không tích hợp thanh toán thật.

Ưu tiên:

Database đơn giản.
Business logic chính xác.
Giao dịch tài chính an toàn.
Chống race condition.
Background jobs có khả năng phục hồi.
API rõ ràng và nhất quán.

KẾT QUẢ MONG MUỐN

Một backend mô phỏng hoàn chỉnh sử dụng FastAPI, SQLAlchemy Async, PostgreSQL và Redis/ARQ, với 6 bảng dữ liệu chính, hỗ trợ quản lý trạm, đặt trước, sạc vãng lai, thanh toán giả lập và tự động ngắt phiên sạc khi reservation tiếp theo bắt đầu.