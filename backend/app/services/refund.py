"""Quy tắc hoàn cọc khi huỷ lịch đặt (Strategy Pattern — bản FastAPI thuần).

Trong Spring Boot, mẫu Strategy thường là ``interface RefundStrategy`` +
``List<RefundStrategy>`` được Spring tự inject. FastAPI không có DI container cho
collection bean, nên hợp đồng được khai báo bằng ``typing.Protocol`` và các chiến
lược đăng ký trong một dict — vẫn giữ nguyên tinh thần "thay đổi thuật toán độc lập
với nơi sử dụng".
"""

from collections.abc import Callable
from decimal import Decimal
from typing import Protocol

from .pricing import money


class RefundStrategy(Protocol):
    """Hợp đồng tính số tiền được hoàn từ tiền cọc."""

    name: str

    def refund(self, deposit: Decimal, remaining_seconds: float) -> Decimal: ...


class FullRefundStrategy:
    """Huỷ trước ``start_time`` từ 1 giờ trở lên: hoàn 100% cọc."""

    name = "cancel-full-refund"

    def refund(self, deposit: Decimal, remaining_seconds: float) -> Decimal:
        return money(deposit)


class HalfRefundStrategy:
    """Huỷ trước ``start_time`` dưới 1 giờ: hoàn 50% cọc."""

    name = "cancel-half-refund"

    def refund(self, deposit: Decimal, remaining_seconds: float) -> Decimal:
        return money(deposit * Decimal("0.5"))


class NoShowForfeitStrategy:
    """Quá ``end_time`` mà chủ lịch không tới sạc: mất 100% cọc."""

    name = "no-show-forfeit"

    def refund(self, deposit: Decimal, remaining_seconds: float) -> Decimal:
        return Decimal("0.00")


class ForcedRefundStrategy:
    """Admin chuyển trụ offline: hoàn 100% cọc."""

    name = "forced-refund"

    def refund(self, deposit: Decimal, remaining_seconds: float) -> Decimal:
        return money(deposit)


CANCEL_FULL_REFUND = FullRefundStrategy()
CANCEL_HALF_REFUND = HalfRefundStrategy()
NO_SHOW_FORFEIT = NoShowForfeitStrategy()
FORCED_REFUND = ForcedRefundStrategy()

#: Ngưỡng 1 giờ — biên quyết định hoàn 100% hay 50%.
FULL_REFUND_THRESHOLD_SECONDS = 3600


def select_cancel_refund_strategy(remaining_seconds: float) -> RefundStrategy:
    """Chọn chiến lược hoàn cọc theo thời gian còn lại tới ``start_time``."""
    if remaining_seconds >= FULL_REFUND_THRESHOLD_SECONDS:
        return CANCEL_FULL_REFUND
    return CANCEL_HALF_REFUND


def compute_cancel_refund(deposit: Decimal, remaining_seconds: float) -> Decimal:
    """Số tiền hoàn khi người dùng chủ động huỷ lịch."""
    return select_cancel_refund_strategy(remaining_seconds).refund(
        deposit, remaining_seconds
    )


REFUND_STRATEGIES: dict[str, RefundStrategy] = {
    strategy.name: strategy
    for strategy in (
        CANCEL_FULL_REFUND,
        CANCEL_HALF_REFUND,
        NO_SHOW_FORFEIT,
        FORCED_REFUND,
    )
}

RefundRule = Callable[[Decimal, float], Decimal]

__all__ = [
    "CANCEL_FULL_REFUND",
    "CANCEL_HALF_REFUND",
    "FORCED_REFUND",
    "FULL_REFUND_THRESHOLD_SECONDS",
    "NO_SHOW_FORFEIT",
    "REFUND_STRATEGIES",
    "FullRefundStrategy",
    "ForcedRefundStrategy",
    "HalfRefundStrategy",
    "NoShowForfeitStrategy",
    "RefundStrategy",
    "compute_cancel_refund",
    "select_cancel_refund_strategy",
]
