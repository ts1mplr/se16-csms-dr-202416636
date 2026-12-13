# Design Pattern — Strategy (Mẫu Chiến lược)

Tài liệu này trình bày mẫu thiết kế **Strategy** (nhóm Behavioral Pattern — GoF) và đối chiếu cách áp dụng thực tế vào các bài toán nghiệp vụ có nhiều nhánh chính sách trong hệ thống CSMS (Dòng 31 checklist).

---

## 1. Định nghĩa

**Strategy** là mẫu thiết kế hành vi cho phép tách một nhóm các thuật toán hoặc quy tắc xử lý cùng mục đích thành các lớp độc lập, dùng chung một giao diện thống nhất, sao cho chúng có thể hoán đổi cho nhau ở runtime mà không phải sửa code của phần gọi (Context).

Trong thực tế lập trình backend, mẫu này thường thay thế cho các chuỗi `if / elif / else` phình to khi một nghiệp vụ phải xử lý nhiều trường hợp theo vai trò, trạng thái hoặc chính sách tính tiền.

---

## 2. Cấu trúc chuẩn (UML Class Diagram)

```mermaid
classDiagram
    class Context {
        -strategy: Strategy
        +set_strategy(strategy: Strategy) void
        +execute(...) Result
    }

    class Strategy {
        <<interface>>
        +calculate(...) Result
    }

    class ConcreteStrategyA {
        +calculate(...) Result
    }

    class ConcreteStrategyB {
        +calculate(...) Result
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
| Dễ viết unit test độc lập cho từng chiến lược tính tiền/hoàn cọc mà không cần dựng cả endpoint. | Phía chọn chiến lược (factory/router/service) vẫn phải biết các chiến lược đang có để gán đúng loại. |
| Giảm độ phức tạp rẽ nhánh lồng nhau trong các hàm service lớn. | Với codebase thuần hàm (`async def`), việc chuyển sang class đòi hỏi giữ thống nhất style toàn dự án. |

---

## 4. Hiện trạng trong mã nguồn CSMS và các điểm phù hợp để áp dụng

### 4.1 Hiện trạng thực tế
Qua rà soát toàn bộ `backend/app/services/` và `frontend/app/src/`, các module nghiệp vụ của CSMS hiện được viết theo phong cách **hàm bất đồng bộ thuần túy (`async def`)** và sử dụng rẽ nhánh `if / elif / else` trực tiếp, **chưa cài đặt Strategy Pattern thành các class `ABC`/`Protocol` riêng**.

Tuy nhiên, trong mã nguồn hiện tại có **3 điểm rẽ nhánh chính sách rõ rệt** tương ứng trực tiếp với mô hình Strategy Pattern:

| Điểm nghiệp vụ | Vị trí mã nguồn thật | Các nhánh chiến lược đang tồn tại trong code |
| --- | --- | --- |
| **1. Chính sách hoàn cọc hủy lịch (`RefundPolicy`)** | [`backend/app/services/reservation_service.py`](../backend/app/services/reservation_service.py) (`cancel_reservation`) & [`backend/app/services/ticker.py`](../backend/app/services/ticker.py) (`forfeit_no_show`) | - Hủy trước `>= 3600` giây: hoàn **100%** `deposit_amount`.<br>- Hủy trước `< 3600` giây: hoàn **50%** `deposit_amount`.<br>- Quá `end_time` không tới (no-show): hoàn **0%** (`Decimal("0.00")`).<br>- Admin tắt trụ `offline` (`charger_service.py`): hoàn **100%** cọc. |
| **2. Chính sách đối soát thanh toán phiên sạc (`SettlementStrategy`)** | [`backend/app/services/session_service.py`](../backend/app/services/session_service.py) (`settle_session`) | - `free_of_charge=True` (UC-09): không thu phí (`0.00`), hoàn 100% cọc nếu có lịch.<br>- Khách vãng lai (`session.user_id is None`): ghi nhận trả sau toàn bộ `total_amount`.<br>- User có `own_reservation`: kết thúc sớm hoàn phần cọc dư; quá giờ trừ thêm `total - deposit`.<br>- User sạc vãng lai: trừ thẳng `total_amount` từ `users.balance`. |
| **3. Chính sách tính đơn giá & kiểm tra vào sạc (`Pricing` / `StartGuard`)** | [`backend/app/services/pricing.py`](../backend/app/services/pricing.py) (`compute_amount`) & [`backend/app/services/session_service.py`](../backend/app/services/session_service.py) (`start_session`) | - Hiện `compute_amount` dùng công thức tuyến tính `(end - start) / 3600 * price_per_hour`.<br>- `start_session` phân nhánh kiểm tra điều kiện theo 3 đối tượng: đang trong khung đặt trước, khách vãng lai (`guest_block_minutes`), hoặc user thường (`balance >= price`). |

*(Ở Frontend, [`frontend/app/src/components/StatusBadge.tsx`](../frontend/app/src/components/StatusBadge.tsx) và [`frontend/app/src/lib/format.ts`](../frontend/app/src/lib/format.ts) xử lý hiển thị trạng thái theo bảng ánh xạ `Record<string, ...>` — thiên về lookup table hơn là thuật toán Strategy.)*

---

## 5. Thiết kế Strategy Pattern đề xuất cho CSMS

Để không làm xáo trộn luồng xử lý hiện tại của nhóm mà vẫn minh họa rõ cách áp dụng Strategy Pattern đúng ngữ cảnh Python 3.12 + FastAPI, dưới đây là thiết kế cho **Chính sách hoàn cọc hủy lịch (`RefundStrategy`)** và **Chính sách đối soát phiên sạc (`SessionSettlementStrategy`)**.

### 5.1 Sơ đồ lớp áp dụng cho `cancel_reservation` & `settle_session`

```mermaid
classDiagram
    class RefundStrategy {
        <<Protocol>>
        +compute_refund(deposit: Decimal) Decimal
    }
    class FullRefundStrategy {
        +compute_refund(deposit: Decimal) Decimal
    }
    class HalfRefundStrategy {
        +compute_refund(deposit: Decimal) Decimal
    }
    class NoRefundStrategy {
        +compute_refund(deposit: Decimal) Decimal
    }
    class ReservationContext {
        +select_refund_strategy(remaining_seconds: float) RefundStrategy
        +cancel_reservation(...)
    }

    ReservationContext --> RefundStrategy : sử dụng
    RefundStrategy <|.. FullRefundStrategy
    RefundStrategy <|.. HalfRefundStrategy
    RefundStrategy <|.. NoRefundStrategy
```

### 5.2 Ánh xạ từ mã nguồn hiện tại sang Strategy Pattern

Trong [`backend/app/services/reservation_service.py`](../backend/app/services/reservation_service.py), đoạn tính hoàn cọc hiện tại là:

```python
deposit = money(reservation.deposit_amount)
remaining_seconds = (reservation.start_time - now).total_seconds()
refund = deposit if remaining_seconds >= 3600 else money(deposit * Decimal("0.5"))
```

Khi áp dụng **Strategy Pattern** bằng `typing.Protocol` (giữ nguyên tính bất biến dữ liệu với `Decimal` từ `pricing.money`), có thể tách thành:

```python
from decimal import Decimal
from typing import Protocol

from .pricing import money


class RefundStrategy(Protocol):
    def compute_refund(self, deposit: Decimal) -> Decimal: ...


class FullRefundStrategy:
    """Hoàn 100% cọc: hủy trước >= 1 giờ hoặc trụ bị admin chuyển offline."""
    def compute_refund(self, deposit: Decimal) -> Decimal:
        return money(deposit)


class HalfRefundStrategy:
    """Hoàn 50% cọc: hủy sát giờ (< 1 giờ trước start_time)."""
    def compute_refund(self, deposit: Decimal) -> Decimal:
        return money(deposit * Decimal("0.5"))


class NoRefundStrategy:
    """Mất 100% cọc: quá end_time mà không tới sạc (no-show)."""
    def compute_refund(self, deposit: Decimal) -> Decimal:
        return Decimal("0.00")


def pick_cancel_refund_strategy(remaining_seconds: float) -> RefundStrategy:
    if remaining_seconds >= 3600:
        return FullRefundStrategy()
    return HalfRefundStrategy()
```

Lúc đó `cancel_reservation` trong `reservation_service.py`, `forfeit_no_show` trong `ticker.py` và `set_offline` trong `charger_service.py` đều dùng chung một hợp đồng `RefundStrategy.compute_refund(deposit)`. Khi cần thêm chính sách mới (ví dụ hoàn 80% nếu hủy trong khoảng 30–60 phút, hoặc miễn phí hủy lần đầu cho khách VIP), nhóm chỉ cần bổ sung một `ConcreteStrategy` mới mà không phải sửa logic trừ/cộng ví trong transaction.

### 5.3 Mở rộng tương tự cho `settle_session` (`session_service.py`)

Với `settle_session` trong [`backend/app/services/session_service.py`](../backend/app/services/session_service.py), 4 nhánh `if free_of_charge / elif session.user_id is None / elif own_reservation is not None / else` có thể tách thành 4 chiến lược đối soát triển khai cùng giao diện `SettlementStrategy.settle(...)`:
1. `OfflineFreeSettlementStrategy`: đặt `total = 0.00`, hoàn 100% cọc nếu có lịch đặt.
2. `GuestPostpaidSettlementStrategy`: ghi nhận khoản thanh toán sau sạc của khách vãng lai (`user_id = None`).
3. `ReservedUserSettlementStrategy`: đối soát tiền cọc với thực dùng (hoàn dư nếu kết thúc sớm, trừ bù nếu quá giờ).
4. `WalkInUserSettlementStrategy`: trừ trực tiếp `total_amount` vào số dư ví của User.

---

## 6. Kết luận

- Mã nguồn CSMS hiện ưu tiên sự đơn giản theo mô hình hàm service (`reservation_service.py`, `session_service.py`, `pricing.py`) nên chưa tạo hệ thống class Strategy riêng.
- Các quy tắc hoàn cọc (`100% / 50% / 0%`), đối soát phiên sạc (`Guest / Reserved / Walk-in / Offline`) và công thức tính phí (`compute_amount`) đều đã có cấu trúc phân nhánh tách bạch, sẵn sàng chuyển sang Strategy Pattern khi dự án mở rộng thêm chính sách giá hoặc hạng thành viên.
