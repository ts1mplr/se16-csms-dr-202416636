# Design Patterns — Ghi chú chuyển đổi Spring Boot → FastAPI (CSMS)

> Tài liệu này giải thích **vì sao một số mục trong file Excel mẫu `172880_SE_xx_Checklist_Template.xlsx` không khớp** với dự án CSMS, và **cách các pattern tương ứng được hiện thực bằng FastAPI/SQLAlchemy thuần**. File Excel mẫu được thiết kế cho dự án Spring Boot + MySQL (dòng 27–32 ghi Singleton / MVC / Strategy / Observer, dòng 44 kỳ vọng `@RestController`), trong khi CSMS dùng **Python FastAPI + PostgreSQL**.

---

## 1. Bảng đối chiếu tổng quan

| # | Mục trong Excel (mẫu Spring Boot) | Kỳ vọng kiểu Spring | Cách CSMS thực hiện (FastAPI) | Đạt? |
| :---: | --- | --- | --- | :---: |
| 28 | Singleton (`@Service` + IoC, 67 bean) | Spring IoC container tạo 1 instance mỗi `@Component` | Module Python nạp một lần: `settings`, `engine`, `AsyncSessionLocal` + `lru_cache` cho `get_settings` | ✅ |
| 29 | MVC Architecture | `@RestController` → `@Service` → `@Repository` → JPA | `routers/*.py` → `services/*.py` → `db/queries/*.py` → SQLAlchemy `models/` | ✅ |
| 30 | (Đầu mục con) Lớp truy xuất dữ liệu | 19 `JpaRepository` + JDBC store | **6 module truy vấn** trong `app/db/queries/` (users, stations, chargers, reservations, sessions, payments) + `transaction.py` (Unit of Work) | ⚠️ **Đổi hình thức** — xem mục 4 |
| 31 | Strategy | `interface XStrategy` + `List<XStrategy>` được Spring inject | `typing.Protocol` + dict `REFUND_STRATEGIES` chọn theo điều kiện (`services/refund.py`) | ✅ |
| 32 | Observer | `ApplicationEventPublisher` + `@EventListener` (Spring) | **Không hiện thực** — dùng transaction đồng bộ + `ticker` chạy nền bằng `asyncio` | ❌ **Không dùng** — xem mục 5 |
| 44 | Backend API endpoint | Controller SpringMVC | **30** operation (29 `@router.*` + 1 `health`) trên **6** router | ✅ |

---

## 2. Singleton: Spring Bean ↔ module Python

**Spring Boot:**
```java
@Service // container tạo duy nhất 1 bean, inject qua constructor
public class RefundPolicy { ... }
```

**CSMS (FastAPI):**
```python
# app/core/config.py — module chỉ nạp 1 lần trong tiến trình
@lru_cache
def get_settings() -> Settings: ...
settings = get_settings()

# app/db/session.py — engine/connection pool dùng chung
engine = create_async_engine(settings.database_url, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
```

**Vì sao đạt tinh thần Singleton dù không có `getInstance()`:** cơ chế `sys.modules` của Python đảm bảo mỗi module chỉ được thực thi đúng một lần; `lru_cache` bảo đảm `get_settings()` trả về cùng một thực thể. Trong FastAPI, `Depends(get_settings)` là điểm tiêm (injection) tương đương `@Autowired`, đồng thời cho phép ghi đè khi test.

> **Ghi chú cho người chấm:** Excel đếm "67 bean Spring" — con số này **không có tương đương 1-1** ở FastAPI. Đếm đúng phải là: 1 `settings` + 1 `engine` + 1 `AsyncSessionLocal` + 6 model + 6 router + 6 module truy vấn + 7 module service (charger, pricing, refund, reservation, session, station, ticker).

---

## 3. Strategy: được hiện thực thực sự bằng `Protocol`

Trước đây chính sách hoàn cọc chỉ là `if/else` nằm rải trong service (nên chưa đạt Strategy). Hiện nay đã tách thành module riêng `backend/app/services/refund.py`:

```python
class RefundStrategy(Protocol):
    name: str
    def refund(self, deposit: Decimal, remaining_seconds: float) -> Decimal: ...

class FullRefundStrategy:      # huỷ >= 1 giờ   → 100%
class HalfRefundStrategy:      # huỷ < 1 giờ    → 50%
class NoShowForfeitStrategy:   # no-show        → 0%
class ForcedRefundStrategy:    # admin offline  → 100%

REFUND_STRATEGIES = {"cancel-full-refund": ..., "cancel-half-refund": ..., ...}
```

Sự khác biệt với Spring: Spring tự tiêm `List<RefundStrategy>` cho mọi bean implement interface; FastAPI không có DI container cho collection, nên dùng **dict đăng ký tường minh** + hàm chọn `select_cancel_refund_strategy(remaining_seconds)`. Đây là cách viết Strategy phổ biến trong Python (dùng `Protocol` thay vì abstract base class để không bắt buộc kế thừa).

Kiểm chứng: `backend/tests/test_refund_strategy.py`.

---

## 4. Repository: vì sao KHÔNG dùng Repository Pattern kiểu Spring

Đây là điểm **"lai tạp"** đã được gỡ bỏ. Bản cũ có thư mục `app/repositories/` gồm `BaseRepository(Generic[T])` + 6 lớp `*Repository(db)` — mô phỏng `JpaRepository` của Spring nhưng **không mang lại lợi ích** trong FastAPI:

| Tiêu chí | Repository Pattern (Spring) | CSMS hiện tại (FastAPI thuần) |
| --- | --- | --- |
| Mục đích | Cho phép Spring Data sinh implementation, hỗ trợ nhiều implementation của interface | Không cần — Python không cần interface để DI |
| Đăng ký | `@Repository` bean, Spring quản lý vòng đời | Không có container; session được `Depends(get_db)` cấp theo request |
| Lưu trữ state | Bean singleton giữ `EntityManager` proxy | Hàm thuần nhận `AsyncSession` ở tham số đầu |
| Test | Mock interface | Truyền session giả (hoặc `Mock(spec=AsyncSession)`) trực tiếp |
| Transaction | `@Transactional` (AOP) | `async with transaction(db)` (`app/db/transaction.py`) |

**Cấu trúc hiện tại:**

```text
backend/app/
├── core/
│   └── config.py            # Settings (Singleton cấp process)
├── db/
│   ├── session.py           # Base, engine, AsyncSessionLocal, get_db, create_all
│   ├── transaction.py       # transaction(db): commit/rollback thay @Transactional
│   └── queries/             # ← TẦNG TRUY CẬP DỮ LIỆU (thay app/repositories/)
│       ├── users.py         # 6 hàm
│       ├── stations.py      # 5 hàm
│       ├── chargers.py      # 12 hàm
│       ├── reservations.py  # 16 hàm
│       ├── sessions.py      # 12 hàm
│       └── payments.py      # 5 hàm
├── models/                   # 6 ORM model quan hệ thuần
├── schemas/                  # Pydantic v2 DTO (validate request/response)
├── routers/                  # 6 router — Controller của FastAPI
├── services/                 # 9 module nghiệp vụ (hàm async nhận db)
├── deps.py                   # Depends: get_db, get_current_user, get_current_admin
├── security.py               # Argon2, JWT, HMAC guest token
├── seed.py                   # Seed idempotent
└── main.py                   # FastAPI app + lifespan (create_all, seed, ticker)
```

**Quy ước ràng buộc (được kiểm tra tự động):**
- Chỉ `app/db/queries/*` được gọi `select()`, `db.scalar()`, `db.execute()`.
- Router/service không được tạo `*Repository(db)` / `*Store(db)`.
- Thư mục `app/repositories` không được tồn tại nữa.

Kiểm chứng: `backend/tests/test_architecture.py`.

---

## 5. Observer: vì sao CSMS KHÔNG dùng

> **Trạng thái trong checklist: dòng 32 — C = 1, D = 0 (chưa đạt 100%).**
> Đây là mục **duy nhất** trong nhóm Design Pattern không đạt, và là **chủ đích thiết kế**,
> không phải thiếu sót.

Excel mẫu dòng 32 kỳ vọng `ApplicationEventPublisher` / `@EventListener`. CSMS **cố ý không áp dụng** vì lý do nghiệp vụ:

1. **Tính nguyên tử là yêu cầu bắt buộc.** Mọi thao tác tiền bạc của một phiên sạc (trừ cọc → hoàn tiền → ghi `payment` → đóng `reservation` → đổi `charger.status`) **phải thành công hoặc rollback toàn bộ**. Trong Spring, `@EventListener` mặc định chạy **sau khi transaction đã commit** (hoặc phải cấu hình `@TransactionalEventListener(phase = BEFORE_COMMIT)`) — dễ gây lệch trạng thái nếu listener lỗi.
2. **Không có nghiệp vụ nào thực sự "bất đồng bộ".** Hệ thống giả lập không có email thật, không có message broker; mọi side-effect phải đồng bộ.
3. **Thay bằng 2 cơ chế phù hợp hơn:**
   - **Đồng bộ trong transaction:** `settle_session()` và `set_offline()` gọi trực tiếp trong `async with transaction(db)`.
   - **Tác vụ theo mốc thời gian:** `services/ticker.py` chạy mỗi 5 giây trong `lifespan` (tương đương `@Scheduled(fixedRate=5000)` của Spring) để xử lý UC-07, EB-02, EB-03.

**Ánh xạ thay thế (mapping khi bảo vệ):**

| Spring Boot | CSMS (FastAPI) | Hiện thực |
| --- | --- | --- |
| `ApplicationEventPublisher` + `@EventListener` | *(không có)* | — |
| `@TransactionalEventListener` (đồng bộ trước commit) | `async with transaction(db)` | [`db/transaction.py`](../backend/app/db/transaction.py) |
| `@Scheduled(fixedRate = 5000)` | `ticker_loop` trong `lifespan` | [`services/ticker.py`](../backend/app/services/ticker.py) |
| `TaskExecutor` / `@Async` | `asyncio.create_task` | [`main.py`](../backend/app/main.py) |

Nếu **bắt buộc** phải có Observer, hướng bổ sung tối thiểu mà không phá ACID: thêm `EventBus`
`asyncio` + observer **chỉ ghi log** (không ghi DB), phát event **sau khi commit** tại tầng router.
CSMS hiện chưa cần vì không có hành vi nào thật sự tách rời transaction.

---

## 6. Bảng ánh xạ khái niệm Spring Boot → FastAPI

Dùng bảng này khi cần giải thích với người chấm quen Spring:

| Spring Boot | FastAPI / SQLAlchemy | File trong CSMS |
| --- | --- | --- |
| `@SpringBootApplication` | `FastAPI(...)` + `lifespan` | `app/main.py` |
| `@RestController` | `APIRouter` + `@router.get/post` | `app/routers/*.py` |
| `@RequestMapping(prefix)` | `APIRouter(prefix="/api/...")` | `app/routers/*.py` |
| `@RequestBody` DTO | Pydantic `BaseModel` (`payload: XxxIn`) | `app/schemas/__init__.py` |
| `@Valid` | Pydantic `Field(...)` tự động validate | `app/schemas/__init__.py` |
| `@Autowired` | `Depends(...)` | `app/deps.py` |
| `@Service` | Hàm async trong module `services/` | `app/services/*.py` |
| `@Repository` / `JpaRepository` | Hàm async trong `db/queries/` | `app/db/queries/*.py` |
| `@Entity` (JPA) | `class X(Base)` (SQLAlchemy 2.0 `Mapped`) | `app/models/*.py` |
| `EntityManager` | `AsyncSession` | `app/db/session.py` |
| `@Transactional` | `async with transaction(db):` | `app/db/transaction.py` |
| `@ConfigurationProperties` | `BaseSettings` (pydantic-settings) | `app/core/config.py` |
| `@Scheduled(fixedRate=5000)` | `asyncio.create_task` + `while` + `wait_for` | `app/services/ticker.py` |
| Spring Security `@PreAuthorize` | `Depends(get_current_admin)` | `app/deps.py` |
| `@Component` (Singleton) | Module-level instance / `lru_cache` | `app/core/config.py`, `app/db/session.py` |
| `@EventListener` | *(không dùng — xem mục 5)* | — |

---

## 7. Tóm tắt để trả lời khi bị hỏi

> "Dự án không dùng Spring Boot mà dùng **FastAPI + PostgreSQL**. Vì vậy vài mục trong file Excel mẫu không có tương đương trực tiếp: Repository Pattern và Observer/Event Bus đặc thù của Spring đã được thay bằng hàm truy vấn `db/queries/` + transaction tường minh và `ticker` chạy nền. Các pattern còn lại (Singleton, MVC/Layered, Strategy, DI) đều có hiện thực tương ứng trong `backend/app/`. Danh sách và vị trí cụ thể xem [`docs/design-patterns-fastapi.md`](./design-patterns-fastapi.md) và [`docs/design-patterns.md`](./design-patterns.md)."
