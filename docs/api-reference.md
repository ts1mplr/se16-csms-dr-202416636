# Backend API Reference — CSMS

> Tài liệu tham chiếu đầy đủ cho REST API của hệ thống CSMS.
>
> **Nguồn:** danh sách endpoint được trích **trực tiếp từ `app.openapi()`** của ứng dụng đang chạy, không viết tay từ đặc tả. Tài liệu tương tác luôn có sẵn tại **<https://csms.anhduclee.io.vn/docs>** (bản public) và `http://localhost:8000/docs` (khi chạy cục bộ).
>
> **Tổng số:** **26 path · 30 operation** trên 6 nhóm nghiệp vụ + 1 health check.

---

## 1. Thông tin chung

### 1.1 Base URL

| Môi trường | Base URL |
| --- | --- |
| **Public (đã triển khai)** | **`https://csms.anhduclee.io.vn`** |
| Docker Compose (trực tiếp backend, cục bộ) | `http://localhost:8000` |
| Qua frontend Nginx (proxy `/api/`, cục bộ) | `http://localhost:5173` |
| Local dev (`fastapi dev`) | `http://localhost:8001` |

Tất cả endpoint nghiệp vụ đều có tiền tố **`/api`**.

> **Trên môi trường public:** Frontend và Backend cùng origin, Nginx proxy `/api/*` sang backend.
> Do đó gọi `https://csms.anhduclee.io.vn/api/...` là đủ, không cần thêm cổng hay cấu hình CORS.

### 1.2 Xác thực

Hệ thống dùng **JWT Bearer token** cho người dùng đã đăng nhập, và **HMAC guest token** cho khách vãng lai.

| Cơ chế | Header | Áp dụng cho |
| --- | --- | --- |
| **JWT** | `Authorization: Bearer <access_token>` | Người dùng / Admin đã đăng nhập |
| **Guest token** | `X-Guest-Token: <guest_token>` | Khách vãng lai kết thúc phiên sạc của mình |
| **Không yêu cầu** | — | Các API công khai |

**Lấy JWT:** gọi `POST /api/auth/login`, nhận về trường `access_token`. Token có hạn mặc định **720 phút** (`ACCESS_TOKEN_EXPIRE_MINUTES`).

**Lấy guest token:** gọi `POST /api/sessions/start` **không** kèm header `Authorization`. Khi đó response trả về trường `guest_token`. Đây là token **stateless** — HMAC-SHA256 của `session_id` + `start_time`, server không lưu trữ, nên **không thể** tìm lại nếu làm mất.

> ℹ️ Swagger UI: nhấn nút **Authorize** ở góc trên bên phải, dán JWT (không cần gõ chữ `Bearer`).

### 1.3 Định dạng dữ liệu

| Loại | Quy ước |
| --- | --- |
| **Thời gian** | ISO-8601. Backend chuẩn hoá về **UTC**; client nên gửi kèm offset, ví dụ `2026-12-15T09:00:00+07:00` |
| **Tiền tệ** | Đơn vị **VND**, kiểu số thực (`float`) trong JSON |
| **Mã trạng thái** | Chuỗi: `available` / `charging` / `offline`, `booked` / `closed`, `charging` / `completed` |
| **Khoá chính** | Số nguyên (`BIGSERIAL`) |
| **Lỗi** | `{"detail": "<thông báo tiếng Việt>"}` |

### 1.4 Bảng mã lỗi

| HTTP | Ý nghĩa | Khi nào |
| --- | --- | --- |
| `200` | OK | Truy vấn thành công |
| `201` | Created | Tạo mới thành công (đăng ký, đặt chỗ, bắt đầu sạc, tạo trạm/trụ) |
| `204` | No Content | Thành công, không trả nội dung (đổi mật khẩu, xoá) |
| `400` | Bad Request | Dữ liệu không hợp lệ (sai thời lượng đặt trước, sai mật khẩu hiện tại) |
| `401` | Unauthorized | Thiếu JWT, token hết hạn, hoặc tài khoản không tồn tại |
| `402` | Payment Required | Số dư không đủ để đặt cọc / đủ cho 1 giờ sạc |
| `403` | Forbidden | Không phải admin, hoặc không phải chủ phiên sạc |
| `404` | Not Found | Không tìm thấy tài nguyên |
| `409` | Conflict | Xung đột trạng thái (trùng giờ, trụ bận, trùng username…) |
| `422` | Unprocessable Entity | Lỗi validate schema do FastAPI/Pydantic sinh tự động |

---

## 2. Nhóm Health

### `GET /api/health`

Kiểm tra ứng dụng còn sống. Không cần xác thực.

**Response `200`:**

```json
{ "status": "ok" }
```

---

## 3. Nhóm Auth — `/api/auth`

### 3.1 `POST /api/auth/register` — Đăng ký

Không cần xác thực. **UC-01**.

**Body:**

```json
{ "username": "nguoidung01", "password": "abc123456" }
```

| Trường | Ràng buộc |
| --- | --- |
| `username` | 3–100 ký tự, **duy nhất** |
| `password` | 6–128 ký tự (hash Argon2 khi lưu) |

**Response `201`:**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": { "id": 5, "username": "nguoidung01", "is_admin": false, "balance": 0.0 }
}
```

**Lỗi:** `409` *"Tên đăng nhập đã được sử dụng."*

---

### 3.2 `POST /api/auth/login` — Đăng nhập

Không cần xác thực. **UC-01**.

**Body:** `{ "username": "admin", "password": "123456" }`

**Response `200`:** giống cấu trúc của register (201 ở trên).

**Lỗi:** `401` *"Tên đăng nhập hoặc mật khẩu không đúng."*

> Tài khoản admin được seed tự động theo `ADMIN_USERNAME` / `ADMIN_PASSWORD` trong `.env` (mặc định `admin` / `123456`).

---

### 3.3 `GET /api/auth/me` — Thông tin tài khoản hiện tại

🔒 **JWT bắt buộc**

**Response `200`:**

```json
{ "id": 5, "username": "nguoidung01", "is_admin": false, "balance": 970000.0 }
```

**Lỗi:** `401` *"Bạn cần đăng nhập để thực hiện thao tác này."*

---

### 3.4 `POST /api/auth/change-password` — Đổi mật khẩu

🔒 **JWT bắt buộc**

**Body:** `{ "current_password": "abc123456", "new_password": "xyz987654" }`

**Response:** `204` (không có nội dung)

**Lỗi:**

- `400` *"Mật khẩu hiện tại không đúng."*
- `400` *"Mật khẩu mới phải khác mật khẩu hiện tại."*

---

## 4. Nhóm Wallet — `/api/wallet`

### 4.1 `POST /api/wallet/topup` — Nạp tiền ví giả lập

🔒 **JWT bắt buộc**. **UC-01**.

**Body:** `{ "amount": 500000 }`

| Trường | Ràng buộc |
| --- | --- |
| `amount` | Số nguyên, `> 0`, `<= 100000000` (100 triệu) |

**Response `200`:** trả lại thông tin user sau khi cộng tiền.

```json
{ "id": 5, "username": "nguoidung01", "is_admin": false, "balance": 500000.0 }
```

> ⚠️ **Quy ước làm tròn:** cột `users.balance` là `NUMERIC(12,0)` kèm `CHECK (balance = TRUNC(balance))` — số dư **luôn là số nguyên VND**.

---

### 4.2 `GET /api/wallet/payments` — Lịch sử thanh toán

🔒 **JWT bắt buộc**. Trả danh sách `payment` của chính người dùng, mới nhất trước.

**Response `200`:**

```json
[
  {
    "id": 12,
    "session_id": 8,
    "user_id": 5,
    "amount": 52500.0,
    "paid_at": "2026-12-13T02:30:00Z",
    "charger_code": "HT-02",
    "station_address": "Trạm sạc Hồ Tây – 12 Thanh Niên, Tây Hồ, Hà Nội"
  }
]
```

---

## 5. Nhóm Stations — `/api/stations`

### 5.1 `GET /api/stations` — Danh sách trạm sạc (kèm tìm kiếm)

Không cần xác thực. **UC-02**.

**Query:**

| Tham số | Kiểu | Bắt buộc | Mô tả |
| --- | --- | --- | --- |
| `q` | string, ≤ 255 | ⬜ | Từ khoá địa chỉ. **Tìm được cả tiếng Việt không dấu** (chuẩn hoá NFD, `đ` → `d`, không phân biệt hoa/thường) |

**Response `200`:**

```json
[
  {
    "id": 1,
    "address": "Trạm sạc Hồ Tây – 12 Thanh Niên, Tây Hồ, Hà Nội",
    "lat": 21.0455,
    "lon": 105.823,
    "price_per_hour": 35000.0,
    "charger_count": 3,
    "available_count": 3,
    "charging_count": 0
  }
]
```

> 💡 Ví dụ tìm kiếm: `?q=ho tay` vẫn khớp *"Trạm sạc Hồ Tây"*.

---

### 5.2 `GET /api/stations/{station_id}` — Chi tiết trạm

Không cần xác thực. **UC-02**.

**Response `200`:**

```json
{
  "station": { "id": 1, "address": "...", "lat": 21.0455, "lon": 105.823, "price_per_hour": 35000.0, "...": "..." },
  "chargers": [
    {
      "id": 1,
      "code": "HT-01",
      "status": "available",
      "is_charging": false,
      "reserved_now": false,
      "next_reservation": { "id": 7, "start_time": "2026-12-13T03:00:00Z", "end_time": "2026-12-13T04:00:00Z" },
      "reservations": [ { "id": 7, "start_time": "...", "end_time": "..." } ],
      "active_session": null
    }
  ]
}
```

| Trường | Ý nghĩa |
| --- | --- |
| `reserved_now` | Có lượt đặt `booked` đang trong khung giờ hiện tại |
| `next_reservation` | Lượt đặt sắp tới gần nhất |
| `active_session.is_guest` | `true` nếu phiên đang chạy là của khách vãng lai |

**Lỗi:** `404` *"Không tìm thấy trạm sạc."*

---

## 6. Nhóm Reservations — `/api/reservations`

### 6.1 `POST /api/reservations` — Đặt trước khung giờ & trừ cọc

🔒 **JWT bắt buộc**. **UC-03**.

**Body:**

```json
{
  "charger_id": 1,
  "start_time": "2026-12-15T09:00:00+07:00",
  "end_time": "2026-12-15T10:00:00+07:00"
}
```

**Điều kiện:**

| Quy tắc | Thông báo lỗi |
| --- | --- |
| `end_time > start_time` | `400` *"Thời gian kết thúc phải sau thời gian bắt đầu."* |
| Thời lượng ≥ `MIN_RESERVATION_MINUTES` (15 phút) | `400` *"Thời lượng đặt trước tối thiểu 15 phút."* |
| Thời lượng ≤ `MAX_RESERVATION_HOURS` (24 giờ) | `400` *"Thời lượng đặt trước tối đa 24 giờ."* |
| `start_time` ≥ hiện tại + 1 giờ | `400` *"Chỉ được đặt trước ít nhất 1 tiếng."* |
| Trụ tồn tại | `404` *"Không tìm thấy trụ sạc."* |
| Trụ không `offline` | `409` *"Trụ sạc đang bảo trì, không thể đặt trước."* |
| Không trùng khung giờ khác đang `booked` | `409` *"Khung giờ này đã có người đặt trước trên trụ sạc."* |
| `balance >= deposit_amount` | `402` *"Số dư không đủ để đặt cọc. Cần X ₫, hiện có Y ₫."* |

**Công thức cọc:** `deposit_amount = ROUND((end_time − start_time) / 3600 × price_per_hour, 2)`

**Response `201`:**

```json
{
  "id": 9,
  "user_id": 5,
  "charger_id": 1,
  "start_time": "2026-12-15T02:00:00Z",
  "end_time": "2026-12-15T03:00:00Z",
  "deposit_amount": 35000.0,
  "refund_amount": 0.0,
  "status": "booked",
  "charger_code": "HT-01",
  "station_address": "Trạm sạc Hồ Tây – 12 Thanh Niên, Tây Hồ, Hà Nội"
}
```

---

### 6.2 `GET /api/reservations/me` — Lịch sử đặt trước

🔒 **JWT bắt buộc**. Trả toàn bộ lịch đặt của người dùng, mới nhất trước.

**Response `200`:** mảng `ReservationOut` (cấu trúc như trên).

---

### 6.3 `POST /api/reservations/{reservation_id}/cancel` — Huỷ & hoàn cọc

🔒 **JWT bắt buộc**. **UC-04**.

**Chính sách hoàn cọc:**

| Thời điểm huỷ | Tỷ lệ hoàn | Công thức |
| --- | --- | --- |
| Trước `start_time` **≥ 1 giờ** | **100%** | `refund_amount = deposit_amount` |
| Trước `start_time` **< 1 giờ** | **50%** | `refund_amount = ROUND(deposit_amount × 0.5, 2)` |

**Response `200`:** `ReservationOut` với `status = "closed"` và `refund_amount` tương ứng.

**Lỗi:**

- `404` *"Không tìm thấy lịch đặt của bạn."* (kể cả khi lịch thuộc người khác)
- `409` *"Lịch đặt này đã đóng, không thể huỷ."*
- `409` *"Đã tới giờ bắt đầu, không thể huỷ lịch đặt trước."*

> Sau khi huỷ, nếu trụ không còn phiên sạc và không còn lịch `booked` thì trạng thái trụ được đồng bộ về `available`.

---

## 7. Nhóm Sessions — `/api/sessions`

### 7.1 `POST /api/sessions/start` — Bắt đầu phiên sạc

🔓 **Xác thực tùy chọn**: có JWT → phiên của user; không có → phiên của **khách vãng lai**. **UC-05**.

**Body:** `{ "charger_id": 1 }`

**Luật kiểm tra (theo thứ tự):**

| # | Điều kiện | Kết quả |
| --- | --- | --- |
| 1 | Trụ tồn tại | `404` *"Không tìm thấy trụ sạc."* |
| 2 | Trụ ≠ `offline` | `409` *"Trụ sạc đang bảo trì, không thể bắt đầu sạc."* |
| 3 | Trụ không có phiên `charging` khác | `409` *"Trụ sạc đang có phiên sạc khác."* |
| 4 | **Đang trong khung giờ giữ chỗ** của người khác → chặn mọi người trừ chủ lịch | `409` *"Trụ đang trong khung giờ đặt trước của người khác. Vui lòng chọn trụ khác."* |
| 5 | **Khách vãng lai** còn `< GUEST_BLOCK_MINUTES` (15 phút) tới lượt đặt kế tiếp | `409` *"Trụ sắp được giữ chỗ (còn N phút). Khách vãng lai không thể bắt đầu sạc."* (**EB-01**) |
| 6 | **User** không có lịch đặt trên trụ và `balance < price_per_hour` | `402` *"Số dư không đủ cho 1 giờ sạc (X ₫). Vui lòng nạp thêm tiền."* |

> 🔒 Thao tác được bảo vệ bằng `SELECT ... FOR UPDATE` trên bảng `chargers` — hai request đồng thời chỉ **một** thành công (**EB-07**).

**Response `201`:**

```json
{
  "id": 21,
  "user_id": null,
  "charger_id": 1,
  "start_time": "2026-12-13T01:45:00Z",
  "end_time": null,
  "total_amount": 0.0,
  "status": "charging",
  "station_id": 1,
  "charger_code": "HT-01",
  "station_address": "...",
  "price_per_hour": 35000.0,
  "guest_token": "a3f5c9e1...64 ký tự hex"
}
```

> `guest_token` **chỉ có giá trị** khi `user_id = null`. Hãy lưu ngay phía client — server không lưu token này.

---

### 7.2 `POST /api/sessions/{session_id}/stop` — Kết thúc phiên & thanh toán

🔓 **Xác thực tùy chọn** (JWT của chủ phiên, **hoặc** header `X-Guest-Token`). **UC-06**.

**Header:** `X-Guest-Token: <guest_token>` (bắt buộc nếu phiên của khách vãng lai)

**Luật đối soát tiền:**

| Trường hợp | Cách tính |
| --- | --- |
| **Khách vãng lai** | `payment.amount = total_amount` (thanh toán sau khi sạc) |
| **User, kết thúc sớm trong khung giờ đặt** (`now < res.end_time`) | `actual_paid = MIN(total, deposit)`; hoàn `deposit − actual_paid`; đóng reservation (**EB-05**) |
| **User, sạc quá giờ đặt** (`now >= res.end_time`) | Trừ thêm `extra_amount = MAX(0, total − deposit)`; `refund_amount = 0` (**EB-06**, **UC-08**) |
| **User, không có lịch đặt** | Trừ `total_amount` từ số dư |

**Phản ứng phụ:** `sessions.status = "completed"`, ghi bản ghi `payment`, trả `chargers.status = "available"` **ngay lập tức**.

**Response `200`:** `SessionOut` với `end_time` và `total_amount` đã chốt.

**Lỗi:**

- `404` *"Không tìm thấy phiên sạc."*
- `409` *"Phiên sạc này đã kết thúc."*
- `403` *"Bạn không có quyền kết thúc phiên sạc của khách khác."* (sai/thiếu guest token)
- `401` *"Bạn cần đăng nhập để kết thúc phiên sạc này."*
- `403` *"Bạn không phải người đang sạc trên trụ này."*

---

### 7.3 `GET /api/sessions/active` — Phiên đang chạy trên một trụ

Không cần xác thực.

**Query:** `charger_id` (bắt buộc, `> 0`)

**Response `200`:** `SessionOut` của phiên đang `charging`, hoặc `null` nếu trụ đang rảnh.

---

### 7.4 `GET /api/sessions/me` — Lịch sử phiên sạc của tôi

🔒 **JWT bắt buộc**

**Response `200`:** mảng `SessionOut`, mới nhất trước.

---

### 7.5 `GET /api/sessions/{session_id}` — Chi tiết phiên sạc

Không cần xác thực.

**Response `200`:** `SessionOut`

**Lỗi:** `404` *"Không tìm thấy phiên sạc."*

---

## 8. Nhóm Admin — `/api/admin`

> 🔒 **Toàn bộ nhóm này yêu cầu JWT của tài khoản có `is_admin = true`.**
> Nếu không phải admin: `403` *"Chỉ quản trị viên mới được truy cập chức năng này."*

### 8.1 `GET /api/admin/overview` — Thống kê tổng quan

**Response `200`:**

```json
{
  "total_stations": 14,
  "total_chargers": 36,
  "chargers_available": 30,
  "chargers_charging": 4,
  "chargers_offline": 2,
  "active_sessions": 4,
  "booked_reservations": 7,
  "completed_sessions": 120,
  "total_revenue": 4250000.0,
  "total_refunded": 350000.0
}
```

---

### 8.2 `GET /api/admin/stations` — Danh sách trạm

**Response `200`:** mảng `StationOut` (như API công khai).

### 8.3 `GET /api/admin/stations/{station_id}` — Chi tiết trạm

**Response `200`:** `StationDetailOut` (trạm + danh sách trụ chi tiết).

### 8.4 `POST /api/admin/stations` — Tạo trạm

**Body:**

```json
{ "address": "Trạm sạc mới – Địa chỉ, Hà Nội", "lat": 21.0, "lon": 105.8, "price_per_hour": 32000 }
```

| Trường | Ràng buộc |
| --- | --- |
| `address` | 3–255 ký tự |
| `lat` | −90 … 90 |
| `lon` | −180 … 180 |
| `price_per_hour` | `> 0`, `<= 100000000` |

**Response `201`:** `StationOut`

### 8.5 `PUT /api/admin/stations/{station_id}` — Cập nhật trạm

**Body:** như `POST`. **Response `200`:** `StationOut`.

> Đổi `price_per_hour` **không** hồi tố các phiên/lịch đã tạo — chúng giữ giá trị đã chốt.

### 8.6 `DELETE /api/admin/stations/{station_id}` — Xoá trạm

**Response:** `204`

**Lỗi:** `409` *"Trạm đã có lịch sử đặt chỗ/phiên sạc nên không thể xoá. Hãy chuyển các trụ sang offline nếu muốn ngừng phục vụ."*

> Xoá trạm **cascade** sang các trụ của trạm (`ON DELETE CASCADE`), nên hệ thống chặn xoá khi còn dữ liệu lịch sử.

### 8.7 `POST /api/admin/stations/{station_id}/chargers` — Thêm trụ

**Body:** `{ "code": "HT-04" }` (1–50 ký tự)

**Response `201`:** `ChargerOut`. Trụ mới có `status = "available"`.

**Lỗi:** `409` *"Mã trụ đã tồn tại trong trạm này."* (ràng buộc `UNIQUE (station_id, code)`)

### 8.8 `PUT /api/admin/chargers/{charger_id}` — Sửa mã trụ

**Body:** `{ "code": "HT-05" }` → **Response `200`:** `ChargerOut`

### 8.9 `DELETE /api/admin/chargers/{charger_id}` — Xoá trụ

**Response:** `204`

**Lỗi:** `409` *"Trụ đã có lịch sử đặt chỗ/phiên sạc nên không thể xoá. Hãy chuyển trụ sang offline thay vì xoá."*

### 8.10 `POST /api/admin/chargers/{charger_id}/status` — Đổi trạng thái trụ ⭐

Đây là endpoint phức tạp nhất của hệ thống. **UC-09**.

**Body:** `{ "status": "offline" }` hoặc `{ "status": "available" }` (chỉ chấp nhận 2 giá trị này)

**Khi chuyển sang `offline` — toàn bộ trong MỘT transaction:**

1. Nếu đang có phiên `charging`:
   - **User app:** hoàn **100%** cọc còn hiệu lực; phiên không bị thu phí (`total_amount = 0`).
   - **Khách vãng lai:** không tính tiền — `total_amount = 0`, `payment.amount = 0`.
2. Mọi `reservations` đang `booked`: hoàn **100%** `deposit_amount`, chuyển `status = "closed"`.
3. `chargers.status = "offline"` — từ nay không ai đặt chỗ hay sạc được.

**Response `200`:**

```json
{
  "charger": { "id": 2, "code": "HT-02", "status": "offline", "...": "..." },
  "stopped_sessions": 1,
  "refunded_reservations": 2
}
```

| Trường | Ý nghĩa |
| --- | --- |
| `stopped_sessions` | Số phiên sạc bị ngắt |
| `refunded_reservations` | Số lượt đặt được hoàn 100% cọc |

**Khi chuyển về `available`:** `stopped_sessions = 0`, `refunded_reservations = 0`; trạng thái được đồng bộ lại theo thực tế phiên sạc.

### 8.11 `GET /api/admin/sessions` — Tất cả phiên sạc

**Query:** `limit` (mặc định `100`, kẹp trong `1…500`)

**Response `200`:** mảng `SessionOut` (kèm `charger_code`, `station_address`, `price_per_hour`), mới nhất trước.

### 8.12 `GET /api/admin/reservations` — Tất cả lịch đặt

**Query:** `limit` (như trên). **Response `200`:** mảng `ReservationOut`.

### 8.13 `GET /api/admin/payments` — Tất cả giao dịch

**Query:** `limit` (như trên).

**Response `200`:**

```json
[
  {
    "id": 42,
    "session_id": 18,
    "user_id": null,
    "amount": 17500.0,
    "paid_at": "2026-12-13T04:00:05Z",
    "charger_code": "KN-01",
    "station_address": "...",
    "username": null
  }
]
```

> `user_id = null` + `username = null` ⇒ đây là giao dịch của **khách vãng lai**.

---

## 9. Bảng tra cứu nhanh toàn bộ endpoint

| # | Method | Path | Auth | Nhóm |
| --- | --- | --- | --- | --- |
| 1 | `GET` | `/api/health` | — | Health |
| 2 | `POST` | `/api/auth/register` | — | Auth |
| 3 | `POST` | `/api/auth/login` | — | Auth |
| 4 | `GET` | `/api/auth/me` | JWT | Auth |
| 5 | `POST` | `/api/auth/change-password` | JWT | Auth |
| 6 | `POST` | `/api/wallet/topup` | JWT | Wallet |
| 7 | `GET` | `/api/wallet/payments` | JWT | Wallet |
| 8 | `GET` | `/api/stations` | — | Stations |
| 9 | `GET` | `/api/stations/{station_id}` | — | Stations |
| 10 | `POST` | `/api/reservations` | JWT | Reservations |
| 11 | `GET` | `/api/reservations/me` | JWT | Reservations |
| 12 | `POST` | `/api/reservations/{reservation_id}/cancel` | JWT | Reservations |
| 13 | `POST` | `/api/sessions/start` | Tùy chọn | Sessions |
| 14 | `POST` | `/api/sessions/{session_id}/stop` | JWT **hoặc** Guest | Sessions |
| 15 | `GET` | `/api/sessions/active` | — | Sessions |
| 16 | `GET` | `/api/sessions/me` | JWT | Sessions |
| 17 | `GET` | `/api/sessions/{session_id}` | — | Sessions |
| 18 | `GET` | `/api/admin/overview` | Admin | Admin |
| 19 | `GET` | `/api/admin/stations` | Admin | Admin |
| 20 | `POST` | `/api/admin/stations` | Admin | Admin |
| 21 | `GET` | `/api/admin/stations/{station_id}` | Admin | Admin |
| 22 | `PUT` | `/api/admin/stations/{station_id}` | Admin | Admin |
| 23 | `DELETE` | `/api/admin/stations/{station_id}` | Admin | Admin |
| 24 | `POST` | `/api/admin/stations/{station_id}/chargers` | Admin | Admin |
| 25 | `PUT` | `/api/admin/chargers/{charger_id}` | Admin | Admin |
| 26 | `DELETE` | `/api/admin/chargers/{charger_id}` | Admin | Admin |
| 27 | `POST` | `/api/admin/chargers/{charger_id}/status` | Admin | Admin |
| 28 | `GET` | `/api/admin/sessions` | Admin | Admin |
| 29 | `GET` | `/api/admin/reservations` | Admin | Admin |
| 30 | `GET` | `/api/admin/payments` | Admin | Admin |

**Tổng: 26 path · 30 operation.**

---

## 10. Ví dụ luồng gọi API hoàn chỉnh

Ví dụ: user đăng ký → nạp tiền → đặt chỗ 1 giờ tại trạm Hồ Tây (35.000 ₫/giờ).

```bash
BASE=https://csms.anhduclee.io.vn   # hoặc http://localhost:8000 khi chạy cục bộ

# 1. Đăng ký
curl -s -X POST $BASE/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"demo01","password":"abc123456"}'
# -> { access_token, user: { balance: 0 } }

TOKEN=<access_token ở bước 1>

# 2. Nạp 500.000 ₫
curl -s -X POST $BASE/api/wallet/topup \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"amount":500000}'
# -> { balance: 500000.0 }

# 3. Tìm trạm Hồ Tây (không dấu vẫn khớp)
curl -s "$BASE/api/stations?q=ho%20tay"

# 4. Xem chi tiết trạm để lấy id trụ
curl -s $BASE/api/stations/1

# 5. Đặt chỗ 1 giờ -> cọc 35.000 ₫
curl -s -X POST $BASE/api/reservations \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"charger_id":1,"start_time":"2026-12-15T09:00:00+07:00","end_time":"2026-12-15T10:00:00+07:00"}'
# -> { deposit_amount: 35000.0, status: "booked" }

# 6. Kiểm tra số dư: 465.000 ₫
curl -s $BASE/api/auth/me -H "Authorization: Bearer $TOKEN"
```

**Ví dụ khách vãng lai:**

```bash
# Bắt đầu sạc không cần đăng nhập
curl -s -X POST $BASE/api/sessions/start \
  -H "Content-Type: application/json" -d '{"charger_id":3}'
# -> { id: 21, user_id: null, guest_token: "..." }

# Kết thúc (phải gửi kèm guest_token)
curl -s -X POST $BASE/api/sessions/21/stop \
  -H "X-Guest-Token: <guest_token>"
```

---

## 11. Ghi chú triển khai ảnh hưởng tới API

| Ghi chú | Ảnh hưởng tới client |
| --- | --- |
| **Số dư ví là số nguyên VND** (`NUMERIC(12,0)` + `CHECK TRUNC`) | Không bao giờ thấy `balance` lẻ thập phân; `deposit_amount` và `payment.amount` vẫn có 2 chữ số |
| **Phiên sạc tối đa 2 giờ** — ticker tự ngắt | Một phiên có thể kết thúc mà client không gọi `/stop` |
| **Ticker chạy mỗi 5 giây** | Trạng thái có thể trễ tối đa ~5 giây so với thời gian thực |
| **Guest token không lưu server** | Mất token ⇒ mất quyền kết thúc phiên; phải chờ ticker hoặc admin can thiệp |
| **422 do Pydantic** | Thông báo lỗi validate có cấu trúc `{"detail": [{...}]}`, khác với lỗi nghiệp vụ `{"detail": "..."}` (dạng chuỗi) |

---

## 12. Tài liệu liên quan

| Tài liệu | Nội dung |
| --- | --- |
| [`AGENTS.md`](../AGENTS.md) | Đặc tả nghiệp vụ gốc: 9 Use Case, 8 Edge Case |
| [`docs/backend-design.md`](backend-design.md) | Kiến trúc tầng, chiến lược khoá, cơ chế ticker |
| [`docs/component-diagram.md`](component-diagram.md) | Sequence Diagram cho các luồng phức tạp |
| [`docs/test-scenario.md`](test-scenario.md) | Kịch bản kiểm thử End-to-End dùng các API này |
