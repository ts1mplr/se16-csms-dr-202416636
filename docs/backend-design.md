# Backend Design — CSMS

> Tài liệu mô tả **kiến trúc và các quyết định thiết kế** của backend CSMS: phân tầng, chiến lược khoá dữ liệu, cơ chế thời gian thực, xác thực, và cách xử lý từng Use Case / Edge Case.
>
> Mọi nội dung đều đối chiếu với mã nguồn trong `backend/app/`.

---

## 1. Kiến trúc phân tầng

```mermaid
graph TD
    A["Client (React SPA / curl)"] --> B["Router Layer<br/>backend/app/routers/"]
    B --> C["Dependency Layer<br/>deps.py · database.get_db"]
    B --> D["Service Layer<br/>backend/app/services/"]
    D --> E["Model Layer<br/>backend/app/models/"]
    E --> F[("PostgreSQL")]
    G["Ticker (background)<br/>services/ticker.py"] --> D
    G --> E

    C -. "xác thực JWT / admin" .-> B
    B -. "Pydantic schemas" .-> A

    style B fill:#e3f2fd,stroke:#1976d2
    style D fill:#f3e5f5,stroke:#7b1fa2
    style E fill:#e8f5e9,stroke:#388e3c
    style G fill:#fff3e0,stroke:#f57c00
```

### 1.1 Quy ước tầng

| Tầng | Trách nhiệm | **Không** được làm |
| --- | --- | --- |
| **Router** | Định nghĩa endpoint, chọn schema vào/ra, gọi service | Chứa quy tắc nghiệp vụ phức tạp; gọi `select()`/`db.execute()` |
| **Dependency** | Xác thực, phân quyền, cung cấp `AsyncSession` | Truy vấn nghiệp vụ |
| **Service** | Toàn bộ quy tắc nghiệp vụ, tính tiền, transaction | Phụ thuộc vào HTTP (trừ `HTTPException` để báo lỗi); gọi `select()` |
| **Query (`db/queries/`)** | Câu truy vấn SQLAlchemy theo bảng | Quyết định commit/rollback; chứa quy tắc nghiệp vụ |
| **Model** | Ánh xạ ORM, ràng buộc dữ liệu | Logic nghiệp vụ, truy vấn |

> **Lý do tách Service:** service được dùng chung cho **cả** router và ticker. Nhờ vậy UC-07 (ticker ngắt phiên) dùng lại **đúng** logic `settle_session` của UC-06, đảm bảo không lệch công thức tiền giữa hai luồng.
>
> **Lý do tách Query:** đây là kiến trúc **FastAPI/SQLAlchemy thuần** — hàm async nhận `AsyncSession`, không dùng Repository Pattern kiểu Spring (`JpaRepository` + `@Component` bean). Bảng ánh xạ đầy đủ Spring Boot → FastAPI: [`docs/design-patterns-fastapi.md`](./design-patterns-fastapi.md).

### 1.2 Danh sách module

| File | Trách nhiệm |
| --- | --- |
| `main.py` | Khởi tạo FastAPI, lifespan (tạo bảng, seed, chạy ticker), mount router |
| `core/config.py` | `Settings` (pydantic-settings), Singleton qua `@lru_cache` |
| `db/session.py` | `Base`, `engine`, `AsyncSessionLocal`, `get_db()`, `create_all()` |
| `db/transaction.py` | `transaction(db)` — commit/rollback thay `@Transactional` |
| `db/queries/{users,stations,chargers,reservations,sessions,payments}.py` | Hàm truy vấn dữ liệu theo bảng (thay `app/repositories/`) |
| `deps.py` | Alias `DbSession`, `OptionalUser`, `CurrentUser`, `CurrentAdmin` |
| `security.py` | Argon2 hash, JWT encode/decode, HMAC guest token |
| `seed.py` | Seed idempotent: admin + 14 trạm + 36 trụ |
| `routers/*.py` | 6 nhóm endpoint |
| `schemas/__init__.py` | Toàn bộ Pydantic v2 request/response model |
| `services/pricing.py` | **Nguồn sự thật duy nhất** cho công thức tiền |
| `services/refund.py` | Strategy Pattern cho chính sách hoàn cọc (100%/50%/0%) |
| `services/station_service.py` | Read model trạm/trụ (dùng chung router công khai & admin) |
| `services/session_service.py` | Bắt đầu/kết thúc phiên, `settle_session` |
| `services/reservation_service.py` | Tạo/huỷ lịch đặt, hoàn cọc |
| `services/charger_service.py` | Đồng bộ trạng thái trụ, set offline/available |
| `services/ticker.py` | Tác vụ nền định kỳ |

> `app/config.py` và `app/database.py` vẫn tồn tại như **shim tương thích** (re-export từ `core/config.py` và `db/session.py`).

---

## 2. Công thức tiền — nguồn sự thật duy nhất

```python
# backend/app/services/pricing.py
def money(value) -> Decimal:
    """Chuẩn hoá tiền tệ VND về 2 chữ số thập phân (ROUND_HALF_UP)."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)

def compute_amount(start: datetime, end: datetime, price_per_hour: Decimal) -> Decimal:
    """amount = ROUND((end - start) / 3600 * price_per_hour, 2)."""
    if end <= start:
        return Decimal("0.00")
    seconds = Decimal(str((end - start).total_seconds()))
    hours = seconds / Decimal("3600")
    amount = money(hours * Decimal(price_per_hour))
    return amount if amount > 0 else Decimal("0.00")
```

**Vì sao tập trung một chỗ?** Công thức được dùng ở **3 nơi**: đặt cọc (UC-03), tính tiền phiên (UC-06), và ticker (UC-07). Nếu mỗi nơi tự viết lại, chỉ cần một chỗ dùng `round()` mặc định của Python (banker's rounding) thay vì `ROUND_HALF_UP` là số tiền sẽ lệch — nghiêm trọng với hệ thống tài chính.

> ⚠️ **`Decimal(str(...))` chứ không phải `Decimal(float)`:** `Decimal(0.1)` → `0.1000000000000000055511151231257827`, còn `Decimal("0.1")` → `0.1`. Luôn đi qua `str()` để tránh sai số nhị phân.

### 2.1 Khác biệt có chủ đích giữa các cột tiền

| Cột | Kiểu | Ràng buộc | Hệ quả |
| --- | --- | --- | --- |
| `users.balance` | `NUMERIC(12, 0)` | `CHECK (balance = TRUNC(balance))` | Số dư **luôn là số nguyên VND** |
| `stations.price_per_hour` | `NUMERIC(10, 2)` | — | Giữ 2 chữ số |
| `reservations.deposit_amount` | `NUMERIC(12, 2)` | — | Giữ 2 chữ số |
| `reservations.refund_amount` | `NUMERIC(12, 2)` | — | Giữ 2 chữ số |
| `sessions.total_amount` | `NUMERIC(12, 2)` | — | Giữ 2 chữ số |
| `payment.amount` | `NUMERIC(12, 2)` | — | Giữ 2 chữ số |

> Đây là **khác biệt so với `AGENTS.md`** (đang ghi `balance NUMERIC(12,2)`). Thiết kế thực tế chọn VND nguyên cho số dư ví để mô phỏng tiền mặt, trong khi các bản ghi giao dịch vẫn giữ độ chính xác 2 chữ số để audit.

---

## 3. Chiến lược khoá & chống tranh chấp

### 3.1 Nguyên tắc

| Nguyên tắc | Hiện thực |
| --- | --- |
| **Khoá bi quan** cho mọi thao tác đọc-rồi-ghi có cạnh tranh | `db.get(Model, id, with_for_update=True)` → `SELECT ... FOR UPDATE` |
| **Thứ tự khoá cố định** | Luôn `charger` **trước**, `session` **sau** |
| **Một transaction cho một thao tác nghiệp vụ** | `commit()` một lần ở cuối service |
| **Đọc trước khi khoá** để tránh khoá dài | Ví dụ `stop_session`: đọc `session` không khoá để lấy `charger_id`, rồi khoá theo đúng thứ tự |

### 3.2 Vì sao thứ tự `charger → session`?

Nếu một luồng khoá `session` rồi mới `charger`, còn luồng khác khoá `charger` rồi mới `session`, hai luồng sẽ **chờ nhau vô hạn** (deadlock). PostgreSQL phát hiện và huỷ một transaction, nhưng request đó sẽ trả lỗi 500.

Mã nguồn đã ghi rõ quy ước này:

```python
# backend/app/services/session_service.py — stop_session
preview = await db.get(ChargingSession, session_id)          # đọc không khoá
charger = await db.get(Charger, preview.charger_id, with_for_update=True)   # 1. khoá charger
session = await db.scalar(
    select(ChargingSession).where(ChargingSession.id == session_id).with_for_update()
)                                                             # 2. khoá session
```

Ticker cũng tuân theo **đúng** thứ tự đó:

```python
# backend/app/services/ticker.py
charger = await db.get(Charger, candidate.charger_id, with_for_update=True)
session = await db.scalar(
    select(ChargingSession).where(ChargingSession.id == candidate.id).with_for_update()
)
```

### 3.3 Bảng tài nguyên khoá theo thao tác

| Thao tác | Khoá trên `chargers` | Khoá trên `sessions` | Khoá trên `users` | Khoá trên `reservations` |
| --- | --- | --- | --- | --- |
| Đặt chỗ (UC-03) | ✅ | — | ✅ | — |
| Huỷ lịch (UC-04) | ✅ | — | ✅ | ✅ |
| Bắt đầu sạc (UC-05) | ✅ | — | — | — |
| Kết thúc phiên (UC-06) | ✅ | ✅ | ✅ | — |
| Ticker (UC-07/EB-03) | ✅ | ✅ | — | ✅ |
| Admin offline (UC-09) | ✅ | ✅ | ✅ | ✅ |

### 3.4 Kiểm tra sau khi lấy khoá (double-check)

Luôn kiểm tra lại trạng thái **sau khi** đã có khoá, vì có thể đã bị luồng khác thay đổi trong lúc chờ:

```python
if session is None or session.status != "charging":
    continue      # ticker: phiên đã được luồng khác chốt
```

```python
if reservation.status != "booked":
    raise HTTPException(409, "Lịch đặt này đã đóng, không thể huỷ.")
```

---

## 4. Cơ chế thời gian thực — Ticker

### 4.1 Vòng đời

```mermaid
sequenceDiagram
    participant LS as lifespan (main.py)
    participant TK as ticker_loop
    participant DB as PostgreSQL

    LS->>LS: _init_database() (create_all + seed)
    LS->>TK: asyncio.create_task(ticker_loop(stop_event))
    loop mỗi TICK_INTERVAL_SECONDS
        TK->>DB: run_cycle()
        Note over DB: 1. auto_stop_for_next_reservation (UC-07)<br/>2. auto_stop_expired_sessions (max 2h)<br/>3. forfeit_no_show (EB-03)<br/>4. reconcile_all (đồng bộ trạng thái trụ)
        DB-->>TK: commit
    end
    LS->>TK: stop_event.set() + task.cancel()
```

### 4.2 Bốn nhiệm vụ trong một chu kỳ

| # | Hàm | Nhiệm vụ | UC / EB |
| --- | --- | --- | --- |
| 1 | `auto_stop_for_next_reservation` | Ngắt phiên của người đang sạc khi **chạm đúng** `next_res.start_time` của người đặt sau | UC-07, EB-02 |
| 2 | `auto_stop_expired_sessions` | Ngắt phiên đã chạy quá **2 giờ** | Quy ước hệ thống |
| 3 | `forfeit_no_show` | Thu 100% cọc của lịch quá `end_time` mà chủ không tới sạc | EB-03 |
| 4 | `reconcile_all` | Đồng bộ `chargers.status` theo thực tế phiên sạc | UC-04, UC-07 |

### 4.3 Điểm tinh tế nhất: UC-07 vs UC-08

Đây là chỗ dễ cài đặt sai nhất trong toàn hệ thống.

**Yêu cầu nghiệp vụ:**

- Sạc **quá giờ đặt trước** (`NOW() > res.end_time`) thì **vẫn tiếp tục** — không ngắt tại `end_time` (UC-08).
- Nhưng phải nhường trụ **đúng lúc** `start_time` của lượt đặt kế tiếp (UC-07).
- Ngưỡng 15 phút chỉ dùng để **chặn khách vãng lai bắt đầu**, **không** dùng để ngắt phiên.

**Cách hiện thực:**

```python
statement = select(Reservation).where(
    Reservation.charger_id == session.charger_id,
    Reservation.status == "booked",
    Reservation.start_time <= now,              # đã chạm mốc (không phải "sắp tới")
    Reservation.start_time > session.start_time,
    Reservation.user_id.is_distinct_from(session.user_id),   # lượt của người khác
)

ended_at = max(next_reservation.start_time, session.start_time)
await settle_session(db, charger, session, ended_at)
```

| Điểm mấu chốt | Ý nghĩa |
| --- | --- |
| `start_time <= now` | Chỉ xử lý khi **đã chạm** mốc → cho phép sạc quá giờ (UC-08) |
| `is_distinct_from(...)` | Bỏ qua lượt đặt của **chính** người đang sạc |
| `ended_at = max(next_res.start_time, session.start_time)` | Chốt tiền tới **đúng mốc ngắt**, không phải thời điểm ticker phát hiện |

> Nếu dùng `ended_at = now`, ticker phát hiện trễ 1–5 giây sẽ tính **thêm** tiền oan cho người dùng. Dùng `next_reservation.start_time` cho kết quả **xác định** (deterministic) và công bằng.

### 4.4 Xử lý lỗi

```python
async def run_cycle() -> None:
    async with AsyncSessionLocal() as db:
        try:
            # ... 4 nhiệm vụ
            await db.commit()
        except Exception:
            await db.rollback()
            logger.exception("Ticker gặp lỗi, đã rollback chu kỳ này")
```

Ticker **không bao giờ** được để ngoại lệ làm chết vòng lặp — một lỗi tạm thời (ví dụ mất kết nối DB) không được phép dừng toàn bộ cơ chế thời gian thực. Toàn bộ chu kỳ chạy trong **một transaction**: lỗi ở bước nào cũng rollback sạch cả chu kỳ, tránh trạng thái nửa vời.

---

## 5. Xác thực & phân quyền

### 5.1 Ba mức người dùng

| Mức | Cách xác thực | Dependency |
| --- | --- | --- |
| **Khách vãng lai** | Không gửi token (hoặc token sai → coi như ẩn danh) | `get_optional_user` → `None` |
| **User** | `Authorization: Bearer <JWT>` | `get_current_user` |
| **Admin** | JWT có `is_admin = true` | `get_current_admin` |

```python
async def get_optional_user(credentials, db) -> User | None:
    """Trả về user nếu có Bearer token hợp lệ, ngược lại None (dùng cho khách vãng lai)."""
    if credentials is None or not credentials.credentials:
        return None
    try:
        payload = decode_token(credentials.credentials)
    except JWTError:
        return None          # token hỏng → coi như ẩn danh, KHÔNG trả 401
    ...
```

> **Thiết kế có chủ đích:** token hỏng ở `get_optional_user` trả `None` (ẩn danh) thay vì `401`, để một khách vãng lai có token cũ vẫn xem được bản đồ. Các endpoint yêu cầu đăng nhập mới nâng lên `401` qua `get_current_user`.

### 5.2 Guest token (khách vãng lai)

```python
def make_guest_token(session_id: int, start_time: datetime) -> str:
    message = f"{session_id}:{_timestamp_token(start_time)}".encode()
    return hmac.new(settings.jwt_secret.encode(), message, hashlib.sha256).hexdigest()

def verify_guest_token(session_id, start_time, token) -> bool:
    if not token:
        return False
    return hmac.compare_digest(make_guest_token(session_id, start_time), token)
```

| Đặc điểm | Giá trị |
| --- | --- |
| **Stateless** | Không cần thêm cột vào bảng `sessions` |
| **Bí mật** | HMAC-SHA256 với `JWT_SECRET` |
| **Không thể giả mạo** | Không biết secret thì không tạo được token cho `session_id` khác |
| **So sánh an toàn thời gian** | `hmac.compare_digest` chống timing attack |

> ⚠️ **Ràng buộc:** token gắn với `start_time` của phiên, nên nếu `start_time` bị sửa trong DB thì token cũ mất hiệu lực. Token **không bị thu hồi** sau khi kết thúc phiên — nhưng khi đó `session.status != "charging"` nên `/stop` đã trả `409`.

---

## 6. Map Use Case → hàm xử lý

| UC / EB | Hàm / Endpoint | Ghi chú |
| --- | --- | --- |
| **UC-01** Đăng ký/đăng nhập/nạp tiền | `routers/auth.py`, `routers/wallet.py` | Argon2 + JWT |
| **UC-02** Bản đồ & tìm kiếm | `routers/stations.list_stations` | `normalize_vi()` (NFD + `đ`→`d`) |
| **UC-03** Đặt chỗ & cọc | `reservation_service.create_reservation` | Validate thời lượng, chồng lấn, số dư |
| **UC-04** Huỷ & hoàn cọc | `reservation_service.cancel_reservation` | 100% nếu ≥ 1h, 50% nếu < 1h |
| **UC-05** Bắt đầu sạc | `session_service.start_session` | 6 nhánh kiểm tra, `FOR UPDATE` |
| **UC-06** Kết thúc & thanh toán | `session_service.stop_session` → `settle_session` | 4 nhánh đối soát tiền |
| **UC-07** Ngắt theo lượt kế tiếp | `ticker.auto_stop_for_next_reservation` | Chốt tại `next_res.start_time` |
| **UC-08** Sạc quá giờ | `session_service.settle_session` (nhánh `ended_at >= end_time`) | Trừ `extra_amount` |
| **UC-09** Admin offline | `charger_service.set_offline` | Một transaction |
| **EB-01** Khách sát giờ đặt | `session_service.start_session` | `guest_block_minutes` |
| **EB-02** Khách vào sớm rồi bị ngắt | `ticker.auto_stop_for_next_reservation` | — |
| **EB-03** Chủ lịch không đến | `ticker.forfeit_no_show` | `refund_amount = 0` |
| **EB-04** Chủ lịch tới muộn | `queries.reservations.get_reservation_in_window` | Chấp nhận `NOW()` trong `[start, end)` |
| **EB-05** Kết thúc sớm | `session_service.settle_session` | Hoàn `deposit − actual_paid` |
| **EB-06** Sạc quá giờ có lượt sau | `settle_session` + ticker | Chỉ ngắt tại `next_res.start_time` |
| **EB-07** Race condition | `with_for_update=True` | Chỉ một request thắng |
| **EB-08** Offline khi có phiên + lịch | `charger_service.set_offline` | Hoàn 100% cả hai |

---

## 7. Chi tiết `settle_session` — hàm phức tạp nhất

`settle_session` là điểm hội tụ của **UC-06, UC-07, UC-08, EB-05, EB-06, EB-09/EB-08**. Bảng phân nhánh:

| Điều kiện | `paid_amount` | Thay đổi số dư | `refund_amount` | `reservation.status` |
| --- | --- | --- | --- | --- |
| `free_of_charge = True` (UC-09) | `0` | `+ deposit` (hoàn 100%) | `= deposit` | `closed` |
| Có res, `ended_at < res.end_time` (EB-05) | `MIN(total, deposit)` | `+ (deposit − paid)` | `= deposit − paid` | `closed` |
| Có res, `ended_at >= res.end_time` (EB-06) | `total` | `− MAX(0, total − deposit)` | `0` | `closed` |
| Không có res, là user | `total` | `− total` | — | — |
| Khách vãng lai | `total` | (không đổi) | — | — |

Luôn kết thúc bằng:

```python
session.end_time = ended_at
session.total_amount = total
session.status = "completed"
db.add(Payment(session_id=session.id, user_id=session.user_id, amount=money(paid_amount), paid_at=ended_at))
if charger.status != "offline":
    charger.status = "available"
```

> 💡 **`if charger.status != "offline"`:** khi Admin đang tắt trụ (UC-09), hàm `settle_session` được gọi trong cùng transaction với `charger.status = "offline"`. Nếu không có điều kiện này, trụ sẽ bị **bật lại** `available` ngay sau khi tắt — một bug rất dễ mắc.

### 7.1 Suy ra reservation của một phiên

Bảng `sessions` **không** có cột `reservation_id` (giữ schema tối giản 6 bảng). Quan hệ được **suy ra**:

```python
async def find_session_reservation(db, session) -> Reservation | None:
    # 1. Ưu tiên lượt đặt có khung giờ CHỨA start_time của phiên
    # 2. Nếu người dùng bắt đầu sạc SỚM hơn khung giờ của mình → lấy lượt sắp tới gần nhất
```

| Trường hợp | Kết quả |
| --- | --- |
| Phiên bắt đầu **trong** khung giờ đặt | Ghép với lượt đặt đó |
| Phiên bắt đầu **trước** khung giờ (tới sớm) | Ghép với lượt đặt sắp tới của chính user |
| Khách vãng lai | Luôn `None` |
| Không có lịch nào | `None` → xử lý như sạc vãng lai |

**Đánh đổi:** không cần thêm cột, nhưng là suy luận **heuristic** — nếu user có nhiều lịch trên nhiều trụ cùng lúc, việc ghép có thể chọn lượt không mong muốn. Với mô hình giả lập hiện tại, đánh đổi này được chấp nhận để giữ schema 6 bảng.

---

## 8. Những khác biệt so với đặc tả `AGENTS.md`

Các điểm dưới đây là **quyết định triển khai thực tế**, cần biết khi đọc mã nguồn:

| # | Điểm | `AGENTS.md` | Thực tế trong code | Lý do |
| --- | --- | --- | --- | --- |
| 1 | Kiểu `users.balance` | `NUMERIC(12, 2)` | `NUMERIC(12, 0)` + `CHECK TRUNC` | Số dư ví mô phỏng tiền mặt, luôn là VND nguyên |
| 2 | Phiên tối đa | Không quy định | Tự ngắt sau **2 giờ** | Tránh phiên "treo" vô hạn trong môi trường giả lập |
| 3 | Số dư tối thiểu khi sạc | Không quy định | User sạc **không có lịch đặt** phải có `balance ≥ price_per_hour`, nếu không → `402` | Chống sạc âm tiền |
| 4 | Guest token | Không mô tả | HMAC-SHA256 stateless | Không cần thêm cột vào DB |
| 5 | Chặn đặt lịch `< 1 giờ` | "thời điểm hợp lệ theo quy tắc hệ thống" | Bắt buộc `start_time ≥ now + 1 giờ` | Tránh đặt sát giờ |
| 6 | Giới hạn thời lượng | Không quy định | 15 phút … 24 giờ | `MIN_RESERVATION_MINUTES`, `MAX_RESERVATION_HOURS` |

---

## 9. Cấu hình (biến môi trường có ảnh hưởng nghiệp vụ)

| Biến | Mặc định | Ảnh hưởng |
| --- | --- | --- |
| `TICK_INTERVAL_SECONDS` | `5` | Độ trễ phát hiện mốc thời gian |
| `MIN_RESERVATION_MINUTES` | `15` | Thời lượng đặt tối thiểu |
| `MAX_RESERVATION_HOURS` | `24` | Thời lượng đặt tối đa |
| `GUEST_BLOCK_MINUTES` | `15` | Ngưỡng chặn khách vãng lai (EB-01) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `720` | Hạn JWT |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | `admin` / `123456` | Tài khoản admin seed |

> 🔒 **Bảo mật:** `JWT_SECRET` dùng chung cho cả JWT và guest token. Trong môi trường thật **bắt buộc** đổi giá trị mặc định trong `.env`.

---

## 10. Hạn chế đã biết & hướng mở rộng

| Hạn chế | Ảnh hưởng | Hướng khắc phục |
| --- | --- | --- |
| **Một ticker cho mỗi process** | Chạy nhiều worker ⇒ nhiều ticker cùng chạy | Dùng `pg_advisory_lock` hoặc tách scheduler riêng |
| **Suy luận reservation bằng heuristic** | Ghép sai lượt khi user có nhiều lịch đồng thời | Thêm cột `reservation_id` vào `sessions` |
| **Token hỏng bị coi là ẩn danh** | Client không biết token đã hết hạn | Trả `401` riêng cho trường hợp có header nhưng sai |
| **Không có migration** | Dùng `create_all()`, khó tiến hoá schema | Thêm Alembic |
| **Chưa có rate limiting** | Lạm dụng đăng ký/nạp tiền | Thêm middleware giới hạn |
| **Guest token không thu hồi được** | Token cũ vẫn tồn tại sau khi phiên kết thúc | Không nghiêm trọng vì `status != "charging"` đã chặn `/stop` |

---

## 11. Tài liệu liên quan

| Tài liệu | Nội dung |
| --- | --- |
| [`AGENTS.md`](../AGENTS.md) | Đặc tả nghiệp vụ gốc |
| [`docs/api-reference.md`](api-reference.md) | Tham chiếu đầy đủ 26 path / 30 operation |
| [`docs/component-diagram.md`](component-diagram.md) | Sequence Diagram chi tiết 4 luồng chính |
| [`docs/test-scenario.md`](test-scenario.md) | Kịch bản kiểm thử E2E |
| [`docs/design-pattern-singleton.md`](design-pattern-singleton.md) | Singleton và giới hạn của nó so với khoá DB |
