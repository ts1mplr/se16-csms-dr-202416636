"""Tính phí sạc (hàm thuần, không I/O) — thuận lợi cho unit test."""

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def money(value: Decimal | int | float | str) -> Decimal:
    """Chuẩn hoá tiền tệ VND về 2 chữ số thập phân."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def compute_amount(start: datetime, end: datetime, price_per_hour: Decimal) -> Decimal:
    """amount = ROUND((end - start) / 3600 * price_per_hour, 2)."""
    if end <= start:
        return Decimal("0.00")
    seconds = Decimal(str((end - start).total_seconds()))
    hours = seconds / Decimal("3600")
    amount = money(hours * Decimal(price_per_hour))
    return amount if amount > 0 else Decimal("0.00")


def ensure_utc(value: datetime) -> datetime:
    """Chuẩn hoá datetime về UTC; datetime không có tz được coi là UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


__all__ = ["CENT", "compute_amount", "ensure_utc", "money"]
