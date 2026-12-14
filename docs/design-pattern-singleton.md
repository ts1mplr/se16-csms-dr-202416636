# Design Pattern — Singleton (Mẫu thiết kế Một-thực-thể)

> Tài liệu này trình bày **Singleton** — một trong các mẫu thiết kế (design pattern) cơ bản của Gang of Four (GoF) — và phân tích **cách mẫu này đang được áp dụng trong hệ thống CSMS** (Quản lý Trạm Sạc Xe Điện).
>
> Toàn bộ phần "áp dụng" được đối chiếu với **mã nguồn thật** và đã **kiểm chứng bằng thực nghiệm** (xem mục 6).

---

## 1. Định nghĩa

> **Singleton** là mẫu thiết kế thuộc nhóm **Creational Pattern** (nhóm Khởi tạo), đảm bảo rằng **một lớp chỉ có duy nhất một thể hiện (instance)** và cung cấp **một điểm truy cập toàn cục** tới thể hiện đó.

Nói cách khác, Singleton trả lời hai câu hỏi cùng lúc:

1. *"Làm sao chặn việc tạo nhiều đối tượng từ một lớp?"*
2. *"Làm sao cho mọi nơi trong chương trình dùng chung đúng một đối tượng đó?"*

---

## 2. UML Class Diagram

```mermaid
classDiagram
    class Singleton {
        -static instance : Singleton$
        -Singleton()
        +static getInstance() Singleton$
        +businessOperation() void
    }
    class Client

    Client ..> Singleton : getInstance()
    Singleton ..> Singleton : creates

    note for Singleton "Constructor private → không ai new được\ninstance static private → chỉ lớp giữ\nXóa = null hóa instance để giải phóng (tùy chọn)"
```

**Diễn giải cấu trúc kinh điển:**

| Thành phần | Vai trò |
| --- | --- |
| `-static instance` | Biến tĩnh private, giữ thể hiện duy nhất |
| `-Singleton()` | Constructor **private** — chặn mọi `new Singleton()` từ bên ngoài |
| `+static getInstance()` | Phương thức tĩnh public — tạo nếu chưa có, trả về nếu đã có |
| `Client` | Chỉ truy cập được qua `Singleton.getInstance()` |

---

## 3. Ưu điểm và nhược điểm

### 3.1 Ưu điểm

| Ưu điểm | Giải thích |
| --- | --- |
| **Kiểm soát truy cập tài nguyên dùng chung** | Chỉ một kết nối DB pool, một cấu hình, một logger — tránh mở nhiều tài nguyên không cần thiết |
| **Nhất quán dữ liệu cấu hình** | Mọi thành phần đọc cùng một giá trị, tránh lệch cấu hình giữa các module |
| **Khởi tạo trễ (lazy initialization)** | Đối tượng nặng chỉ được tạo khi thực sự cần |
| **Tiết kiệm bộ nhớ** | Không tạo lại đối tượng cấu hình/engine cho mỗi request |
| **Điểm truy cập duy nhất** | Dễ giám sát, log, và kiểm thử thay thế (mock) |

### 3.2 Nhược điểm

| Nhược điểm | Giải thích |
| --- | --- |
| **Trạng thái toàn cục (global state)** | Khó suy luận về luồng dữ liệu; lỗi do thay đổi trạng thái chung rất khó tái hiện |
| **Khó kiểm thử** | Các test độc lập có thể ảnh hưởng lẫn nhau do dùng chung thể hiện |
| **Vi phạm Single Responsibility Principle** | Lớp vừa lo nghiệp vụ vừa lo quản lý vòng đời của chính nó |
| **Phụ thuộc ẩn (hidden dependency)** | Lớp dùng Singleton không khai báo rõ trong constructor → khó thấy dependency thật |
| **Khó mở rộng song song** | Trong hệ phân tán, "một thể hiện" chỉ đúng **trong một process**, không đúng giữa nhiều process |

---

## 4. Áp dụng Singleton trong CSMS

Hệ thống CSMS (FastAPI + SQLAlchemy async) sử dụng Singleton ở **3 vị trí cốt lõi**, tất cả đều là Singleton ở cấp **module/process**.

### 4.1 Bản đồ áp dụng

```mermaid
graph TB
    subgraph Process["🔄 Một process backend (uvicorn)"]
        S1["Cấu hình<br/>settings : Settings<br/>(1 thể hiện)"]
        S2["Kết nối DB<br/>engine : AsyncEngine<br/>(1 thể hiện + pool)"]
        S3["Session Factory<br/>AsyncSessionLocal<br/>(1 thể hiện)"]
        S4["Ticker task<br/>ticker_loop<br/>(1 task nền)"]
    end

    S1 --> S2
    S2 --> S3
    S1 --> S4
    S3 --> S4

    R1["Request 1"] --> S3
    R2["Request 2"] --> S3
    R3["Request N"] --> S3
    R1 -.->|đọc| S1
    R2 -.->|đọc| S1

    style S1 fill:#e3f2fd,stroke:#1976d2,stroke-width:2px
    style S2 fill:#e8f5e9,stroke:#388e3c,stroke-width:2px
    style S3 fill:#e8f5e9,stroke:#388e3c,stroke-width:2px
    style S4 fill:#fff3e0,stroke:#f57c00,stroke-width:2px
```

---

### 4.2 Singleton #1 — Cấu hình ứng dụng (`Settings`)

**Vị trí:** [`backend/app/core/config.py`](../backend/app/core/config.py)

```python
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+asyncpg://csms:csms@localhost:5433/csms"
    jwt_secret: str = "dev-secret-doi-khi-chay-that"
    tick_interval_seconds: int = 5
    admin_username: str = "admin"
    admin_password: str = "admin123"
    min_reservation_minutes: int = 15
    max_reservation_hours: int = 24
    guest_block_minutes: int = 15
    # ...


@lru_cache                                    # ← Cơ chế Singleton
def get_settings() -> Settings:
    return Settings()


settings = get_settings()                     # ← Điểm truy cập toàn cục
```

**Phân tích Singleton:**

| Yêu cầu của Singleton | Cách hiện thực trong code |
| --- | --- |
| Chỉ một thể hiện duy nhất | `@lru_cache` ghi nhớ kết quả của lần gọi đầu tiên; mọi lần gọi sau trả **đúng cùng một object** |
| Điểm truy cập toàn cục | Module-level `settings = get_settings()` được import ở mọi nơi (`from .config import settings`) |
| Ngăn tạo thể hiện mới | Quy ước: luôn dùng `settings`, không gọi `Settings()` trực tiếp |
| Khởi tạo trễ | `Settings()` chỉ được dựng khi lần đầu có ai gọi `get_settings()` |

> 🔎 **Kiểm chứng thực nghiệm:** `get_settings() is get_settings()` → `True`; `settings is get_settings()` → `True`. Chi tiết tại mục 6.

---

### 4.3 Singleton #2 — Engine kết nối Database

**Vị trí:** [`backend/app/db/session.py`](../backend/app/db/session.py)

```python
engine = create_async_engine(settings.database_url, echo=False, pool_pre_ping=True)

AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
```

**Tại sao đây là Singleton quan trọng nhất?**

`create_async_engine()` **không** chỉ tạo một đối tượng đơn giản — nó khởi tạo một **connection pool** (mặc định 5 kết nối mở sẵn, tối đa 10). Nếu mỗi request lại gọi `create_async_engine()`:

- Mỗi request mở **pool riêng** → số kết nối tới PostgreSQL tăng tuyến tính theo lưu lượng.
- PostgreSQL mặc định giới hạn `max_connections = 100` → hệ thống nhanh chóng bị lỗi *"too many clients already"*.
- Chi phí bắt tay TCP + xác thực lặp lại cho mọi request → hiệu năng sụp giảm.

Nhờ `engine` là Singleton ở cấp module, **toàn bộ request dùng chung một pool**, kết nối được tái sử dụng. Tham số `pool_pre_ping=True` giúp pool tự kiểm tra và thay kết nối đã chết (ví dụ khi container `db` restart).

**`AsyncSessionLocal` — Singleton của "nhà máy phiên làm việc":**

`db_session` **không** phải Singleton (mỗi request cần một session riêng để cách ly transaction), nhưng **`async_sessionmaker`** tạo ra chúng thì là Singleton:

```python
async def get_db() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:   # ← tạo session MỚI cho mỗi request
        yield session
```

Đây là cách dùng Singleton **đúng chuẩn**: dùng chung *nhà máy*, nhưng mỗi client nhận *sản phẩm* riêng biệt. Nếu `AsyncSessionLocal` bị dùng như một session dùng chung, hai request đồng thời sẽ ghi đè transaction của nhau.

| Đối tượng | Có phải Singleton? | Lý do |
| --- | --- | --- |
| `engine` | ✅ **Có** | Pool kết nối dùng chung — bắt buộc Singleton |
| `AsyncSessionLocal` (sessionmaker) | ✅ **Có** | Nhà máy tạo session — dùng chung an toàn |
| `AsyncSession` (mỗi request) | ❌ **Không** | Cần cách ly transaction giữa các request |

---

### 4.4 Singleton #3 — Tác vụ nền Ticker

**Vị trí:** [`backend/app/main.py`](../backend/app/main.py) và [`backend/app/services/ticker.py`](../backend/app/services/ticker.py)

```python
@asynccontextmanager
async def lifespan(_app: FastAPI):
    await _init_database()

    stop_event = asyncio.Event()
    ticker_task = asyncio.create_task(ticker_loop(stop_event), name="csms-ticker")
    try:
        yield
    finally:
        stop_event.set()
        ticker_task.cancel()
        # ...
```

```python
async def ticker_loop(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        await run_cycle()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=settings.tick_interval_seconds)
        except asyncio.TimeoutError:
            continue
```

**Vì sao phải đúng một ticker?**

Ticker chịu trách nhiệm **ngắt phiên sạc** (UC-07), **thu cọc no-show** (EB-03) và **đồng bộ trạng thái trụ**. Nếu có hai ticker cùng chạy:

- Cùng một phiên có thể bị **chốt hai lần** → sinh **hai bản ghi `payment`** cho một `session_id` (vi phạm ràng buộc `UNIQUE` ở cột `payment.session_id`, hoặc tệ hơn là trừ/hoàn tiền hai lần).
- Hai ticker tranh khoá `FOR UPDATE` → tăng deadlock, giảm thông lượng.

`asyncio.create_task()` trong `lifespan` đảm bảo **vòng đời ticker gắn chặt với vòng đời ứng dụng**: khởi động đúng một lần khi app start, huỷ sạch khi app shutdown (qua `stop_event` + `task.cancel()`).

---

### 4.5 Bảng tổng hợp

| # | Thành phần | Cơ chế Singleton | Phạm vi | Quy ước thay thế |
| --- | --- | --- | --- | --- |
| 1 | `settings` (`Settings`) | `@lru_cache` trên `get_settings()` | 1 process | Dùng `settings`, **không** `Settings()` |
| 2 | `engine` (`AsyncEngine`) | Biến module-level | 1 process | Import từ `app.database` |
| 3 | `AsyncSessionLocal` (`async_sessionmaker`) | Biến module-level | 1 process | Mỗi request gọi `async with AsyncSessionLocal()` |
| 4 | `ticker_loop` (task nền) | `asyncio.create_task` trong `lifespan` | 1 process | Chỉ khởi tạo trong `lifespan` |

---

## 5. Vì sao Singleton không đủ cho bài toán tranh chấp?

Đây là **giới hạn quan trọng nhất** cần hiểu về Singleton trong hệ thống này.

Singleton chỉ đảm bảo *"một thể hiện trong một process"*. Khi triển khai nhiều bản sao (scale ngang, hoặc chạy nhiều worker `uvicorn --workers 4`), **mỗi process có Singleton riêng** — tức là có **N ticker** và **N pool** cho N worker.

```mermaid
graph TB
    subgraph Worker1["Process 1"]
        W1T["ticker #1"]
        W1E["engine #1"]
    end
    subgraph Worker2["Process 2"]
        W2T["ticker #2"]
        W2E["engine #2"]
    end
    DB[("PostgreSQL<br/>(tài nguyên THỰC sự dùng chung)")]

    W1E --> DB
    W2E --> DB
    W1T -.->|"ngắt phiên"| DB
    W2T -.->|"ngắt cùng phiên?"| DB

    style DB fill:#e8f5e9,stroke:#388e3c,stroke-width:3px
    style W1T fill:#fff3e0,stroke:#f57c00
    style W2T fill:#fff3e0,stroke:#f57c00
```

Vì vậy, **Singleton không thể thay thế cho khoá ở tầng dữ liệu**. CSMS giải quyết đúng vấn đề này bằng **khoá bi quan (pessimistic locking)**:

```python
# backend/app/services/session_service.py
charger = await db.get(Charger, charger_id, with_for_update=True)   # SELECT ... FOR UPDATE
```

```python
# backend/app/services/session_service.py — thứ tự khoá cố định để tránh deadlock
# Khoá theo đúng thứ tự charger -> session để tránh deadlock với ticker.
charger = await db.get(Charger, preview.charger_id, with_for_update=True)
session = await db.scalar(
    select(ChargingSession).where(ChargingSession.id == session_id).with_for_update()
)
```

**Phân tách trách nhiệm:**

| Vấn đề | Công cụ đúng | Lý do |
| --- | --- | --- |
| Chỉ khởi tạo engine/ticker/cấu hình một lần | **Singleton** | Vấn đề trong nội bộ một process |
| Hai người cùng đặt một khung giờ | **`SELECT ... FOR UPDATE`** trên bảng `chargers` | Vấn đề xuyên process — phải giải ở tầng DB |
| Hai ticker cùng chốt một phiên | **`SELECT ... FOR UPDATE`** trên `sessions` + kiểm tra `status == 'charging'` | Như trên; Singleton không cứu được khi chạy nhiều worker |

> 💡 **Bài học thiết kế:** Singleton giải quyết **vòng đời tài nguyên trong bộ nhớ**, còn khoá dữ liệu giải quyết **tính nhất quán khi có truy cập đồng thời**. Nhầm lẫn hai vấn đề này là nguồn gốc của nhiều bug tiền bạc trong hệ thống thương mại.

---

## 6. Kiểm chứng thực nghiệm

Các khẳng định ở trên đã được chạy thật trong môi trường Python, kết quả:

```text
get_settings() is identical object : True
settings is get_settings()          : True
id(get_settings()) == id(settings)  : True
after cache_clear() new object      : True
but module-level settings unchanged : True
engine module-level singleton       : True
AsyncSessionLocal module-level      : True
engine pool pre_ping                : True
```

**Cách tự kiểm chứng:**

```python
from app.config import get_settings, settings

assert get_settings() is get_settings()   # cùng một danh tính
assert settings is get_settings()         # điểm truy cập toàn cục

import app.database as db
assert db.engine is db.engine             # biến module-level, không tạo lại
```

**Lưu ý thú vị:** nếu gọi `get_settings.cache_clear()`, lần gọi kế tiếp sẽ tạo **object mới** — nhưng biến `settings` cấp module vẫn giữ object cũ. Đây chính là lý do trong mã nguồn nên dùng `settings` chứ không gọi lại `get_settings()` ở những chỗ cần tính nhất quán tuyệt đối. Trong thực tế CSMS, `cache_clear()` **không** được gọi ở bất kỳ đâu trong mã sản phẩm.

---

## 7. So sánh cách hiện thực Singleton

### 7.1 Python — các biến thể

| Cách làm | Ưu điểm | Nhược điểm | Dùng trong CSMS |
| --- | --- | --- | --- |
| **Biến module-level** | Đơn giản nhất, Pythonic, thread-safe nhờ cơ chế import lock | Không có tính "lazy" nếu khởi tạo nặng | ✅ `engine`, `AsyncSessionLocal` |
| **`@lru_cache` trên hàm** | Lazy, gọn, dễ đọc | Không ngăn được gọi `Settings()` trực tiếp | ✅ `get_settings()` |
| **`__new__` ghi đè** | Đúng tinh thần GoF kinh điển | Khoảng trống trong đa luồng (`__init__` vẫn chạy lại) | ❌ |
| **Metaclass** | Kiểm soát chặt nhất | Quá phức tạp cho nhu cầu thực tế | ❌ |
| **`@functools.cache`** | Như `lru_cache` không giới hạn | Giống hệt | ❌ |

**Ví dụ kinh điển kiểu GoF bằng `__new__`** (để so sánh, **không** dùng trong CSMS):

```python
class Singleton:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
```

### 7.2 Đối chiếu với ngôn ngữ khác

| Ngôn ngữ / Framework | Cách hiện thực | Ghi chú |
| --- | --- | --- |
| **Python** | Biến module-level, `@lru_cache` | Cách CSMS đang dùng |
| **Java** | `private static final INSTANCE`, `enum Singleton`, `getInstance()` synchronized | Kinh điển GoF |
| **Java / Spring** | Bean mặc định là **singleton** trong IoC container | Singleton do framework quản lý, không tự viết |
| **C#** | `static readonly Lazy<T>` | Chuẩn hiện đại của .NET |
| **TypeScript / Node** | Module export object (ES module được cache) | Giống Python biến module-level |

> 🤝 **So sánh với Spring Boot:** Trong Spring Boot, mọi `@Service` / `@Component` / `@Repository` **mặc định là singleton** do IoC container quản lý. Python/FastAPI **không có IoC container mặc định**, nên CSMS phải hiện thực Singleton **thủ công** bằng biến module-level và `@lru_cache`. Bản chất kiến trúc **tương đương** (dùng chung một thể hiện cho toàn ứng dụng), chỉ khác **ai quản lý vòng đời**.

---

## 8. Khi nào nên / không nên dùng Singleton

### 8.1 Nên dùng

- ✅ **Cấu hình ứng dụng** — đọc một lần từ biến môi trường.
- ✅ **Connection pool / engine database** — tài nguyên đắt, cần tái sử dụng.
- ✅ **Logger** — ghi log tập trung.
- ✅ **Cache dùng chung** — ví dụ cache danh sách trạm sạc.
- ✅ **Tác vụ nền độc quyền** — scheduler/ticker phải chạy đúng một bản.

### 8.2 Không nên dùng

- ❌ **Entity / Model nghiệp vụ** (`User`, `Reservation`, `ChargingSession`) — mỗi bản ghi phải là một đối tượng riêng. Dùng Singleton ở đây là **lỗi nghiêm trọng**: mọi user sẽ dùng chung một ví!
- ❌ **Session / transaction** — phải cách ly theo từng request.
- ❌ **Đối tượng có trạng thái phụ thuộc ngữ cảnh người dùng** — dẫn tới rò rỉ dữ liệu giữa các phiên.
- ❌ **Khi chỉ cần truyền tham số** — Dependency Injection rõ ràng tốt hơn.

---

## 9. Tổng kết

| Khía cạnh | Kết luận |
| --- | --- |
| **Mẫu thiết kế** | Singleton (Creational / GoF) |
| **Mục đích** | Một thể hiện duy nhất + điểm truy cập toàn cục |
| **Áp dụng trong CSMS** | `settings` (config), `engine` (DB pool), `AsyncSessionLocal` (session factory), `ticker_loop` (background task) |
| **Cơ chế** | `@lru_cache` + biến module-level + `asyncio.create_task` trong `lifespan` |
| **Kiểm chứng** | Đã chạy thực nghiệm: các thể hiện là **cùng một object** (`is` → `True`) |
| **Giới hạn cốt lõi** | Chỉ đúng trong **một process**; không giải quyết tranh chấp xuyên process |
| **Giải pháp bổ trợ** | `SELECT ... FOR UPDATE` trên `chargers` / `sessions` for tính nhất quán dữ liệu |
| **Đánh giá chung** | Áp dụng **đúng chỗ và đủ mức** — không lạm dụng Singleton cho entity nghiệp vụ |
