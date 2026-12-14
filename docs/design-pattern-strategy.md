# Design Pattern — Strategy (Mẫu Chiến lược)

> Tài liệu này trình bày mẫu thiết kế **Strategy** (nhóm Behavioral Pattern — GoF) và cách CSMS **đã hiện thực thực tế** mẫu này trong [`backend/app/services/refund.py`](../backend/app/services/refund.py).

---

## 1. Định nghĩa

**Strategy** là mẫu thiết kế hành vi cho phép tách một nhóm các thuật toán hoặc quy tắc xử lý cùng mục đích ra khỏi nơi sử dụng, đóng gói mỗi thuật toán vào một lớp riêng và cho phép thay đổi linh hoạt giữa chúng tại thời điểm chạy.

---

## 2. Cấu trúc chuẩn (UML Class Diagram)

```mermaid
classDiagram
    class Context {
        -strategy: Strategy
        +set_strategy(strategy: Strategy) void
        +do_something() void
    }

    class Strategy {
        <<interface>>
        +execute() void
    }

    class ConcreteStrategyA {
        +execute() void
    }

    class ConcreteStrategyB {
        +execute() void
    }

    Context o--> Strategy : "ủy quyền xử lý"
    Strategy <|.. ConcreteStrategyA
    Strategy <|.. ConcreteStrategyB
```

| Thành phần | Vai trò |
| --- | --- |
| **Strategy** (`ABC` hoặc `typing.Protocol`) | Khai báo hợp đồng phương thức chung mà mọi chiến lược phải tuân thủ. |
| **ConcreteStrategy** | Cài đặt cụ thể từng biến thể thuật toán/chính sách. |
| **Context** | Giữ tham chiếu tới `Strategy`, chỉ gọi qua giao diện chung mà không cần biết chi tiết thuật toán bên trong. |

---

## 3. Ưu điểm và nhược điểm

| Ưu điểm | Nhược điểm |
| --- | --- |
| Tuân thủ nguyên lý **Open/Closed (OCP)**: thêm chính sách mới chỉ cần viết lớp mới, không sửa nhánh `if/else` cũ. | Tăng số lượng class/file nếu bài toán chỉ có 2 nhánh đơn giản ít thay đổi. |
| Dễ viết unit test độc lập cho từng chiến lược tính tiền/hoàn cọc mà không cần dựng cả endpoint. | Phía chọn chiến lược vẫn phải biết các chiến lược đang có để gán đúng loại. |
| Giảm độ phức tạp rẽ nhánh lồng nhau trong các hàm service lớn. | Phải giữ thống nhất style giữa phần dùng class (Strategy) và phần hàm thuần còn lại. |

---

## 4. Hiện thực trong CSMS — `services/refund.py`

### 4.1 Hợp đồng và các chiến lược

```python
class RefundStrategy(Protocol):
    name: str
    def refund(self, deposit: Decimal, remaining_seconds: float) -> Decimal: ...


class FullRefundStrategy:      # huỷ >= 1 giờ   → hoàn 100% cọc
class HalfRefundStrategy:      # huỷ < 1 giờ    → hoàn 50% cọc
class NoShowForfeitStrategy:   # no-show (quá end_time) → hoàn 0%
class ForcedRefundStrategy:    # admin chuyển trụ offline → hoàn 100%
```

Các thực thể dùng chung duy nhất: `CANCEL_FULL_REFUND`, `CANCEL_HALF_REFUND`, `NO_SHOW_FORFEIT`, `FORCED_REFUND` và dict đăng ký `REFUND_STRATEGIES`.

### 4.2 Context — nơi chọn chiến lược

```python
def select_cancel_refund_strategy(remaining_seconds: float) -> RefundStrategy:
    if remaining_seconds >= FULL_REFUND_THRESHOLD_SECONDS:   # 3600
        return CANCEL_FULL_REFUND
    return CANCEL_HALF_REFUND

def compute_cancel_refund(deposit: Decimal, remaining_seconds: float) -> Decimal:
    return select_cancel_refund_strategy(remaining_seconds).refund(deposit, remaining_seconds)
```

### 4.3 Nơi sử dụng

| Nghiệp vụ | File | Chiến lược |
| --- | --- | --- |
| Huỷ lịch đặt trước (UC-04) | `services/reservation_service.py` → `cancel_reservation` | `compute_cancel_refund(...)` |
| No-show — quá giờ không tới (EB-03) | `services/ticker.py` → `forfeit_no_show` | `NO_SHOW_FORFEIT` |
| Admin chuyển trụ `offline` (UC-09) | `services/charger_service.py` → `set_offline` | `FORCED_REFUND` |

### 4.4 Kiểm chứng

[`backend/tests/test_refund_strategy.py`](../backend/tests/test_refund_strategy.py) kiểm tra biên `3600` giây, giá trị hoàn 100%/50%/0%/100% và bảng đăng ký `REFUND_STRATEGIES`.

---

## 5. Vì sao dùng `Protocol` + dict thay vì `ABC` + DI container?

| Spring Boot | CSMS (FastAPI) |
| --- | --- |
| `interface RefundStrategy` + `@Component` trên từng implementation | `typing.Protocol` + các instance hằng số |
| Spring tự tiêm `List<RefundStrategy>` vào constructor | `REFUND_STRATEGIES` dict đăng ký tường minh |
| `@Qualifier` để chọn bean | `select_cancel_refund_strategy()` trả về instance đúng |

`typing.Protocol` cho **structural typing** (không bắt buộc kế thừa), phù hợp với Python và vẫn kiểm tra kiểu được bằng mypy/pyright. Chi tiết bảng ánh xạ đầy đủ: [`docs/design-patterns-fastapi.md`](./design-patterns-fastapi.md).

---

## 6. Mở rộng trong tương lai

### 6.1 Chính sách hoàn cọc
Thêm `ConcreteStrategy` mới (ví dụ hoàn 80% nếu huỷ trong khoảng 30–60 phút, hoặc miễn phí huỷ lần đầu cho hội viên) chỉ cần thêm một lớp + một dòng trong `REFUND_STRATEGIES`, không phải sửa logic cộng/trừ ví trong transaction.

### 6.2 Chính sách đối soát phiên sạc (`settle_session`)
Hàm `settle_session()` trong [`backend/app/services/session_service.py`](../backend/app/services/session_service.py) hiện vẫn phân nhánh `if free_of_charge / elif session.user_id is None / elif own_reservation is not None / else`. Có thể tách thành 4 chiến lược cùng giao diện `SettlementStrategy.settle(...)`:
1. `OfflineFreeSettlementStrategy`: `total = 0.00`, hoàn 100% cọc nếu có lịch đặt.
2. `GuestPostpaidSettlementStrategy`: ghi nhận thanh toán sau sạc của khách vãng lai (`user_id = None`).
3. `ReservedUserSettlementStrategy`: đối soát cọc với thực dùng (hoàn dư nếu kết thúc sớm, trừ bù nếu quá giờ).
4. `WalkInUserSettlementStrategy`: trừ trực tiếp `total_amount` vào số dư ví.

Chưa tách vì 4 nhánh này chia sẻ nhiều biến trung gian (`account`, `own_reservation`, `paid_amount`) trong cùng một transaction — tách class sẽ làm phức tạp hơn là lợi ích mang lại.

---

## 7. Kết luận

- **Chính sách hoàn cọc đã áp dụng Strategy Pattern thực sự** (Protocol + 4 chiến lược + dict đăng ký), có unit test riêng.
- Các điểm phân nhánh còn lại (`settle_session`, `start_session`) vẫn giữ dạng `if/elif` có cấu trúc rõ ràng và đã có tài liệu mô tả; sẵn sàng chuyển sang Strategy khi cần thêm chính sách giá hoặc hạng thành viên.
