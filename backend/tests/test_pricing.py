import sys
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.pricing import compute_amount, ensure_utc, money  # noqa: E402


class PricingTests(unittest.TestCase):
    def test_money_rounds_half_up_to_two_decimals(self) -> None:
        self.assertEqual(money("10000"), Decimal("10000.00"))
        self.assertEqual(money("123.455"), Decimal("123.46"))
        self.assertEqual(money("123.454"), Decimal("123.45"))

    def test_compute_amount_standard_durations(self) -> None:
        start = datetime(2026, 12, 13, 8, 0, 0, tzinfo=timezone.utc)
        price = Decimal("30000.00")

        self.assertEqual(
            compute_amount(start, start + timedelta(hours=1), price),
            Decimal("30000.00"),
        )
        self.assertEqual(
            compute_amount(start, start + timedelta(minutes=30), price),
            Decimal("15000.00"),
        )
        self.assertEqual(
            compute_amount(start, start + timedelta(minutes=15), price),
            Decimal("7500.00"),
        )

    def test_compute_amount_zero_or_negative_duration_returns_zero(self) -> None:
        start = datetime(2026, 12, 13, 8, 0, 0, tzinfo=timezone.utc)
        price = Decimal("35000.00")

        self.assertEqual(compute_amount(start, start, price), Decimal("0.00"))
        self.assertEqual(
            compute_amount(start, start - timedelta(minutes=10), price),
            Decimal("0.00"),
        )

    def test_ensure_utc_normalizes_naive_and_offset_datetimes(self) -> None:
        naive = datetime(2026, 12, 13, 8, 0, 0)
        self.assertEqual(ensure_utc(naive).tzinfo, timezone.utc)

        vn_tz = timezone(timedelta(hours=7))
        vn_dt = datetime(2026, 12, 13, 15, 0, 0, tzinfo=vn_tz)
        self.assertEqual(
            ensure_utc(vn_dt),
            datetime(2026, 12, 13, 8, 0, 0, tzinfo=timezone.utc),
        )


if __name__ == "__main__":
    unittest.main()
