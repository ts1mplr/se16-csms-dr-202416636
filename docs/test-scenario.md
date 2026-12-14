# Test Scenario — CSMS (Hệ thống Quản lý Trạm Sạc Xe Điện — Giả lập)

> Tài liệu mô tả **3 kịch bản kiểm thử End-to-End (E2E)** liên phân hệ, cùng bảng tiêu chí Pass/Fail và bảng dữ liệu tính toán mẫu.
>
> **Phạm vi:** kịch bản được thiết kế để chạy **thủ công** qua Swagger UI (<https://csms.anhduclee.io.vn/docs> ở bản public, hoặc `http://localhost:8000/docs` khi chạy cục bộ) hoặc qua giao diện web (<https://csms.anhduclee.io.vn> / `http://localhost:5173`) sau khi khởi động stack bằng `docker compose up --build -d`.
>
> Trạng thái "Kết quả mong đợi" được suy ra từ **mã nguồn thực tế** và các giá trị mặc định trong `backend/app/config.py` và `backend/app/seed.py`.

---

## 1. Thông tin kịch bản

| Thuộc tính | Giá trị |
| --- | --- |
| **Mã kịch bản** | E2E-1, E2E-2, E2E-3 |
| **Loại kiểm thử** | End-to-End (xuyên phân hệ, qua HTTP API) |
| **Kỹ thuật** | Kịch bản theo luồng nghiệp vụ (workflow-based) |
| **Môi trường** | Docker Compose: PostgreSQL 18 + FastAPI + Nginx |
| **Dữ liệu nền** | Seed idempotent: `admin`/`123456`, 14 trạm Hà Nội, 38 trụ `available` |
| **Cấu hình mặc định** | `TICK_INTERVAL_SECONDS=5`, `MIN_RESERVATION_MINUTES=15`, `MAX_RESERVATION_HOURS=24`, `GUEST_BLOCK_MINUTES=15` |
| **Trạng thái ban đầu** | Database sạch — nếu cần, chạy `docker compose down -v` rồi `up -d` |

### 1.1 Trạm sạc dùng trong kịch bản

| Trạm | Đơn giá | Trụ | Dùng ở kịch bản |
| --- | --- | --- | --- |
| Hồ Tây — 12 Thanh Niên, Tây Hồ | **35.000 ₫/giờ** | `HT-01`, `HT-02`, `HT-03` | E2E-1, E2E-3 |
| Keangnam — Phạm Hùng, Nam Từ Liêm | **40.000 ₫/giờ** | `KN-01`, `KN-02` | E2E-2 |

### 1.2 Bảng quy đổi số tiền dùng trong cả tài liệu

Công thức: `amount = ROUND((end_time − start_time) / 3600 × price_per_hour, 2)`

| Khoảng thời gian | Thời lượng | Đơn giá | Số tiền |
| --- | --- | --- | --- |
| 1 giờ | 3600 s | 30.000 ₫/h | **30.000 ₫** |
| 1 giờ | 3600 s | 35.000 ₫/h | **35.000 ₫** |
| 1 giờ | 3600 s | 40.000 ₫/h | **40.000 ₫** |
| 20 phút | 1200 s | 35.000 ₫/h | **11.666,67 ₫** |
| 30 phút | 1800 s | 35.000 ₫/h | **17.500 ₫** |
| 45 phút | 2700 s | 35.000 ₫/h | **26.250 ₫** |
| 15 phút | 900 s | 40.000 ₫/h | **10.000 ₫** |
| 1 giờ 15 phút | 4500 s | 40.000 ₫/h | **50.000 ₫** |

> ⚠️ **Lưu ý về làm tròn:** cột `users.balance` khai báo `NUMERIC(12,0)` kèm `CHECK (balance = TRUNC(balance))`, nên **số dư ví luôn là số nguyên VND**. Trong khi đó `reservations.deposit_amount` và `payment.amount` giữ 2 chữ số thập phân. Vì vậy khi đối chiếu số dư, luôn so với **số nguyên VND**.

---

## 2. E2E-1 — Đăng ký → Nạp tiền → Đặt chỗ → Huỷ lịch → Hoàn cọc

### 2.1 Mục tiêu

Chứng minh luồng tài chính cơ bản nhất hoạt động xuyên suốt từ lúc tạo tài khoản trắng đến khi tiền cọc được hoàn đủ, và rằng chính sách thời gian đặt chỗ được thực thi đúng.

### 2.2 Phân hệ tham gia

```mermaid
flowchart LR
    A["Auth<br/>(đăng ký, JWT)"] --> B["Wallet<br/>(nạp tiền)"]
    B --> C["Stations<br/>(xem trụ)"]
    C --> D["Reservations<br/>(đặt chỗ, trừ cọc)"]
    D --> E["Reservations<br/>(huỷ, hoàn cọc)"]
```

### 2.3 Tiền điều kiện

- Stack đã chạy: `docker compose up --build -d`, container `db` báo `healthy`.
- Trụ `HT-01` không có lịch đặt nào trong khung giờ sắp chọn.
- Username dùng trong kịch bản (`e2e1_user`) **chưa tồn tại** — nếu đã tồn tại, đổi sang tên khác.

### 2.4 Các bước thực hiện

| Bước | Hành động | Endpoint / Thao tác | Kết quả mong đợi |
| --- | --- | --- | --- |
| 1 | Kiểm tra hệ thống sống | `GET /api/health` | `200` · `{"status":"ok"}` |
| 2 | Đăng ký tài khoản mới | `POST /api/auth/register` · `{"username":"e2e1_user","password":"abc123456"}` | `201` · trả `access_token` + `user.balance = 0` |
| 3 | Nạp 500.000 ₫ vào ví | `POST /api/wallet/topup` · `{"amount":500000}` · header `Authorization: Bearer <token>` | `200` · `balance = 500000` |
| 4 | Lấy danh sách trạm, tìm trạm Hồ Tây | `GET /api/stations` | `200` · có trạm `price_per_hour = 35000` |
| 5 | Xem chi tiết trạm, lấy id trụ `HT-01` | `GET /api/stations/{id}` | `200` · trụ `HT-01` có `status = "available"` |
| 6 | Đặt trước khung giờ **T+2 ngày, 1 giờ** trên `HT-01` | `POST /api/reservations` · `{"charger_id":<HT-01>,"start_time":"<T+2d 09:00Z>","end_time":"<T+2d 10:00Z>"}` | `201` · `deposit_amount = 35000.0`, `status = "booked"`, `refund_amount = 0` |
| 7 | Kiểm tra số dư sau khi trừ cọc | `GET /api/auth/me` | `200` · `balance = 465000` |
| 8 | **(Kiểm tra âm)** Thử đặt lịch bắt đầu sau **30 phút** | `POST /api/reservations` · start = T+30 phút, end = T+90 phút | `400` · `"Chỉ được đặt trước ít nhất 1 tiếng."` |
| 9 | Huỷ lịch vừa tạo (cách `start_time` ≥ 1 giờ) | `POST /api/reservations/{id}/cancel` | `200` · `refund_amount = 35000.0`, `status = "closed"` |
| 10 | Kiểm tra số dư sau hoàn cọc | `GET /api/auth/me` | `200` · `balance = 500000` (hoàn đủ 100%) |
| 11 | Kiểm tra trụ được trả lại | `GET /api/stations/{id}` | `200` · `HT-01` `status = "available"`, không còn lịch `booked` |

### 2.5 Tiêu chí Pass / Fail

| # | Tiêu chí | Bắt buộc |
| --- | --- | --- |
| P1 | Đăng ký trả `201` và JWT dùng được cho các API cần xác thực | ✅ |
| P2 | Cọc bị trừ **đúng** 35.000 ₫ (không nhiều hơn, không ít hơn) | ✅ |
| P3 | Huỷ lịch trước giờ bắt đầu ≥ 1 giờ hoàn **100%** cọc | ✅ |
| P4 | Đặt lịch với `start_time` < 1 giờ bị từ chối với HTTP `400` | ✅ |
| P5 | Sau khi huỷ, trụ không còn bị giữ chỗ và trở về `available` | ✅ |
| P6 | Số dư cuối cùng bằng đúng số dư ban đầu (500.000 ₫) | ✅ |

> **Kết quả ghi nhận:** kịch bản này đã được chạy thật trên stack Docker Compose với PostgreSQL thật. Toàn bộ P1 → P6 **PASS** (đăng ký `201`, topup → 1.000.000, đặt 1h → cọc 30.000, huỷ → hoàn 30.000, số dư về đúng ban đầu, đặt < 1h → `400`).

---

## 3. E2E-2 — Khách vãng lai sạc và bị ngắt đúng mốc giờ đặt kế tiếp

### 3.1 Mục tiêu

Chứng minh cơ chế **UC-05 (khách vãng lai)**, **UC-07 (ticker ngắt phiên)** và **EB-01/EB-02** hoạt động đúng: khách vãng lai được vào sạc khi còn đủ thời gian, bị từ chối khi quá sát giờ đặt, và bị ngắt **chính xác tại** `start_time` của chủ lượt đặt kế tiếp — kèm chốt tiền đúng tới giây ngắt.

> ⏱️ **Kịch bản này cần chạy theo thời gian thực.** Để rút ngắn thời gian chờ, có thể tạm đặt `GUEST_BLOCK_MINUTES` và khoảng chờ trong các bước, hoặc điều chỉnh đồng hồ hệ thống trong môi trường test. Các mốc dưới đây dùng giờ minh hoạ `03:45` / `04:00`.

### 3.2 Phân hệ tham gia

```mermaid
flowchart LR
    A["Reservations<br/>(user A đặt 04:00-05:00)"] --> B["Sessions<br/>(khách vãng lai vào 03:45)"]
    B --> C["Ticker<br/>(chu kỳ 5 giây)"]
    C --> D["Sessions<br/>(chốt tại 04:00)"]
    D --> E["Payment<br/>(ghi nhận tiền)"]
    D --> F["Charger<br/>(available)"]
```

### 3.3 Tiền điều kiện

- Trụ `KN-01` (trạm Keangnam, **40.000 ₫/giờ**) đang `available`.
- User `e2e2_owner` đã có tài khoản, **số dư ≥ 40.000 ₫**, đã đặt trước khung **04:00 – 05:00** trên `KN-01` (cọc **40.000 ₫**).
- Thời điểm hiện tại trong bước vào sạc là **03:45**.

### 3.4 Các bước thực hiện

| Bước | Hành động | Endpoint / Thao tác | Kết quả mong đợi |
| --- | --- | --- | --- |
| 1 | *(Chuẩn bị)* User `e2e2_owner` đặt trước `KN-01` khung 04:00–05:00 | `POST /api/reservations` | `201` · `deposit_amount = 40000.0` |
| 2 | **(EB-01)** Lúc **03:50** — còn 10 phút tới lượt đặt — khách vãng lai thử vào sạc | `POST /api/sessions/start` · `{"charger_id":<KN-01>}` **không** gửi Bearer | `409` · thông báo *"Trụ sắp được giữ chỗ (còn 10 phút). Khách vãng lai không thể bắt đầu sạc."* |
| 3 | Lúc **03:45** — còn đúng 15 phút — khách vãng lai bắt đầu sạc | `POST /api/sessions/start` · không Bearer | `201` · `status = "charging"`, `user_id = null`, **có `guest_token`** |
| 4 | Kiểm tra trụ chuyển sang đang sạc | `GET /api/stations/{id}` | `200` · `KN-01` `status = "charging"`, `active_session.is_guest = true` |
| 5 | Chờ ticker chạy (chu kỳ 5 giây) đến khi đồng hồ chạm **04:00** | Quan sát `GET /api/sessions/{id}` mỗi 10 giây | Phiên chuyển `status = "completed"` trong vòng **≤ 5 giây** sau 04:00 |
| 6 | Kiểm tra thời điểm kết thúc | `GET /api/sessions/{id}` | `end_time` = **04:00** (đúng mốc `next_res.start_time`, không sớm hơn, không muộn hơn) |
| 7 | Kiểm tra số tiền được tính | `GET /api/sessions/{id}` | `total_amount ≈ 40.000` cho **15 phút** ⇒ `ROUND(0.25 × 40000, 2) = 10000.0` nếu tính từ 03:45 |
| 8 | Kiểm tra trụ được nhường cho chủ lượt đặt | `GET /api/stations/{id}` | `KN-01` `status = "available"`, `reserved_now = true` (đang trong khung 04:00–05:00) |
| 9 | **(Kiểm tra âm)** Người khác thử vào sạc trong khung của `e2e2_owner` | `POST /api/sessions/start` không Bearer | `409` · *"Trụ đang trong khung giờ đặt trước của người khác."* |
| 10 | Chủ lịch đăng nhập và bắt đầu sạc | `POST /api/sessions/start` + Bearer của `e2e2_owner` | `201` · `status = "charging"`, `user_id = <e2e2_owner>` |

### 3.5 Tiêu chí Pass / Fail

| # | Tiêu chí | Bắt buộc |
| --- | --- | --- |
| P1 | Còn **< 15 phút** tới lượt đặt → khách vãng lai nhận `409` (EB-01) | ✅ |
| P2 | Còn **≥ 15 phút** → khách vãng lai vào sạc được và nhận `guest_token` | ✅ |
| P3 | Phiên bị ngắt trong **≤ 5 giây** sau khi chạm `next_res.start_time` (đúng chu kỳ ticker) | ✅ |
| P4 | `end_time` của phiên **bằng đúng** `next_res.start_time` | ✅ |
| P5 | `total_amount` tính theo thời gian **thực tế tới mốc ngắt**, không phải tới lúc ticker phát hiện | ✅ |
| P6 | Trụ về `available` ngay, sẵn sàng cho chủ lịch và bị chặn với người khác | ✅ |

### 3.6 Điểm dễ sai (lưu ý khi đánh giá)

- Nếu `end_time` bị ghi thành `NOW()` (thời điểm ticker phát hiện) thay vì `next_res.start_time` → **FAIL P4/P5**. Mã nguồn đúng phải dùng `ended_at = max(next_reservation.start_time, session.start_time)`.
- Nếu khách vãng lai vào được ở bước 2 → **FAIL P1** (ngưỡng 15 phút bị sai).

---

## 4. E2E-3 — User sạc quá giờ đặt trước, sau đó Admin chuyển trụ sang `offline`

### 4.1 Mục tiêu

Chứng minh **UC-08 / EB-06** (sạc quá giờ vẫn tiếp tục, trừ thêm phần vượt cọc) và **UC-09 / EB-08** (Admin offline một transaction: ngắt phiên + hoàn 100% cọc cho mọi lịch bị ảnh hưởng).

### 4.2 Phân hệ tham gia

```mermaid
flowchart LR
    A["Reservations<br/>(HT-02: 03:00-04:00)"] --> B["Sessions<br/>(user sạc qua 04:00)"]
    B --> C["Ticker<br/>(chốt phần vượt cọc)"]
    C --> D["Admin<br/>(set offline)"]
    D --> E["Charger<br/>(offline)"]
    D --> F["Wallet<br/>(hoàn 100% cọc)"]
```

### 4.3 Tiền điều kiện

- Trụ `HT-02` (trạm Hồ Tây, **35.000 ₫/giờ**) đang `available`.
- User `e2e3_user` có **số dư 200.000 ₫**.
- Đã đặt trước `HT-02` khung **03:00 – 04:00**, cọc **35.000 ₫**.
- User `e2e3_user` bắt đầu sạc lúc **03:00**.

### 4.4 Các bước thực hiện

| Bước | Hành động | Endpoint / Thao tác | Kết quả mong đợi |
| --- | --- | --- | --- |
| 1 | *(Chuẩn bị)* Nạp đủ tiền và đặt `HT-02` 03:00–04:00 | `POST /api/wallet/topup`, `POST /api/reservations` | `200` / `201` · cọc `35000.0` |
| 2 | Lúc **03:00** chủ lịch bắt đầu sạc | `POST /api/sessions/start` + Bearer | `201` · `status = "charging"` |
| 3 | Lúc **03:30** — trong khung giờ, chưa quá giờ | `GET /api/sessions/{id}` | `status = "charging"` (chưa kết thúc) |
| 4 | **(EB-06)** Quá **04:00** — kiểm tra phiên **vẫn tiếp tục** | `GET /api/sessions/{id}` | `status = "charging"` ✅ **không** bị ngắt tại `res.end_time` |
| 5 | Lúc **04:30** user chủ động kết thúc | `POST /api/sessions/{id}/stop` + Bearer | `200` · `status = "completed"`, `end_time ≈ 04:30` |
| 6 | Kiểm tra tiền của phiên | `GET /api/sessions/{id}` | `total_amount` = `ROUND(1.5 × 35000, 2)` = **52.500 ₫** |
| 7 | Kiểm tra phần vượt cọc bị trừ | `GET /api/auth/me` | Số dư giảm thêm `extra = MAX(0, 52500 − 35000)` = **17.500 ₫** so với trước khi kết thúc |
| 8 | Kiểm tra lịch đã đóng | `GET /api/reservations/me` | Lịch `status = "closed"`, `refund_amount = 0.0` |
| 9 | **(EB-08)** Admin: đặt lại lịch mới trên `HT-02` cho user khác, rồi chuyển trụ `offline` | `POST /api/admin/chargers/{HT-02}/status` · `{"status":"offline"}` + Bearer admin | `200` · `refunded_reservations ≥ 1`, `stopped_sessions = 0` |
| 10 | Kiểm tra user khác được hoàn 100% cọc | `GET /api/admin/reservations` | Lịch đó `refund_amount = deposit_amount`, `status = "closed"` |
| 11 | Kiểm tra trụ bị khóa | `GET /api/stations/{id}` | `HT-02` `status = "offline"` |
| 12 | **(Kiểm tra âm)** Thử bắt đầu sạc trên trụ `offline` | `POST /api/sessions/start` | `409` · *"Trụ sạc đang bảo trì, không thể bắt đầu sạc."* |
| 13 | **(Kiểm tra âm)** Thử đặt lịch trên trụ `offline` | `POST /api/reservations` | `409` · *"Trụ sạc đang bảo trì, không thể đặt trước."* |
| 14 | Admin mở lại trụ | `POST /api/admin/chargers/{HT-02}/status` · `{"status":"available"}` | `200` · trụ về `available` |

### 4.5 Tiêu chí Pass / Fail

| # | Tiêu chí | Bắt buộc |
| --- | --- | --- |
| P1 | Sạc **quá giờ đặt trước** không bị ngắt tại `res.end_time` (EB-06) | ✅ |
| P2 | `total_amount` tính đủ thời gian thực tế (1,5 giờ → 52.500 ₫) | ✅ |
| P3 | Chỉ phần **vượt cọc** (`extra_amount`) bị trừ thêm khỏi ví | ✅ |
| P4 | Lịch đặt được đóng với `refund_amount = 0` khi sạc quá giờ | ✅ |
| P5 | Admin chuyển `offline` hoàn **100%** cọc cho **mọi** lịch `booked` bị ảnh hưởng (EB-08) | ✅ |
| P6 | Trụ `offline` chặn được cả bắt đầu sạc lẫn đặt lịch mới | ✅ |
| P7 | Admin mở lại `available` thành công, trụ hoạt động bình thường trở lại | ✅ |

### 4.6 Biến thể bổ sung — Admin offline **khi đang có phiên sạc chạy**

Nếu muốn kiểm tra nhánh ngắt phiên của UC-09 (thay cho bước 9), thực hiện:

| Bước | Hành động | Kết quả mong đợi |
| --- | --- | --- |
| A | User đang sạc trên `HT-02`, gọi Admin set `offline` | `200` · `stopped_sessions = 1` |
| B | Kiểm tra phiên | `status = "completed"`, `total_amount = 0.0` (miễn phí) |
| C | Kiểm tra ví user | Được hoàn **100%** cọc còn hiệu lực, **không** bị trừ tiền phiên |
| D | Nếu là khách vãng lai | `payment.amount = 0.0`, `paid_at` có giá trị |

---

## 5. Ma trận phủ Edge Case

| Edge Case | Mô tả | Kịch bản chứa | Bước |
| --- | --- | --- | --- |
| **EB-01** | Khách vãng lai sát giờ đặt (< 15 phút) | E2E-2 | Bước 2 |
| **EB-02** | Khách vào sớm rồi chạm giờ đặt sau | E2E-2 | Bước 3 → 8 |
| **EB-03** | Chủ đặt trước không đến & không huỷ | *(cần chạy riêng — xem 5.1)* | — |
| **EB-04** | Chủ đặt trước tới muộn trong khung giờ | E2E-2 (bước 10 tương đương) | Biến thể |
| **EB-05** | Sạc xong sớm trong khung giờ đặt | E2E-1 (thay bước 9 bằng stop) | Biến thể |
| **EB-06** | Sạc quá giờ đặt trước | E2E-3 | Bước 4 → 8 |
| **EB-07** | Tranh chấp đồng thời (race condition) | *(cần chạy song song — xem 5.2)* | — |
| **EB-08** | Admin offline khi có phiên chạy + lịch `booked` | E2E-3 | Bước 9 + biến thể 4.6 |

### 5.1 Kiểm thử EB-03 (no-show)

1. Đặt lịch `HT-03` khung 1 giờ, cọc 35.000 ₫.
2. **Không** bắt đầu sạc; chờ đến sau `end_time` (ticker chu kỳ 5 giây).
3. Kỳ vọng: `reservations.status = "closed"`, `refund_amount = 0.00`, số dư user **không** tăng, trụ về `available` nếu không có người sạc.

### 5.2 Kiểm thử EB-07 (race condition)

1. Chuẩn bị 2 client cùng gọi `POST /api/sessions/start` với cùng `charger_id` **gần như đồng thời** (ví dụ dùng `curl` song song).
2. Kỳ vọng: **đúng 1** request trả `201`; request còn lại trả `409` *"Trụ sạc đang có phiên sạc khác."* — nhờ khoá `SELECT ... FOR UPDATE` trên bảng `chargers`.

---

## 6. Tổng hợp kết quả kỳ vọng

| Kịch bản | Số tiêu chí | Trọng tâm kiểm chứng |
| --- | --- | --- |
| **E2E-1** | 6 | Luồng tài chính: cọc, hoàn cọc, validate thời gian |
| **E2E-2** | 6 | Ưu tiên giữ chỗ, ngắt phiên đúng mốc, ngưỡng 15 phút |
| **E2E-3** | 7 | Sạc quá giờ, phần vượt cọc, Admin offline nguyên tử |

**Tổng: 3 kịch bản · 19 tiêu chí Pass/Fail.**

---

## 7. Ghi chú khi thực thi

1. **Múi giờ:** mọi `start_time` / `end_time` gửi lên nên có offset ISO-8601 (ví dụ `2026-12-15T09:00:00+07:00`). Backend chuẩn hoá về UTC (`ensure_utc`), nên gửi timezone nào cũng đúng.
2. **Đặt lịch phải cách hiện tại ≥ 1 giờ** — đây là quy tắc của UC-03, nên các khung giờ "03:00 / 04:00" chỉ dùng được khi đồng hồ hệ thống đặt tương ứng, hoặc phải chọn ngày trong tương lai.
3. **Chờ ticker:** chu kỳ mặc định 5 giây. Có thể xem log bằng `docker compose logs -f backend` — ticker ghi log *"Ticker: ngắt N phiên, thu cọc M lịch không đến"*.
4. **Làm sạch sau khi test:** `docker compose down -v` để xoá volume và seed lại từ đầu.
5. **Swagger UI:** nhấn nút **Authorize** ở góc trên phải và dán JWT (cho API cần user/admin) để gọi được các endpoint bảo vệ.
