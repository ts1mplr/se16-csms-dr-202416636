"""Unit test cho Strategy Pattern hoàn cọc (``app.services.refund``)."""

import sys
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.refund import (  # noqa: E402
    CANCEL_FULL_REFUND,
    CANCEL_HALF_REFUND,
    FORCED_REFUND,
    NO_SHOW_FORFEIT,
    REFUND_STRATEGIES,
    compute_cancel_refund,
    select_cancel_refund_strategy,
)


class RefundStrategyTests(unittest.TestCase):
    def test_cancel_with_at_least_one_hour_left_refunds_full_deposit(self) -> None:
        self.assertIs(select_cancel_refund_strategy(3600), CANCEL_FULL_REFUND)
        self.assertEqual(compute_cancel_refund(Decimal("30000.00"), 7200), Decimal("30000.00"))

    def test_cancel_under_one_hour_refunds_half_deposit(self) -> None:
        self.assertIs(select_cancel_refund_strategy(3599), CANCEL_HALF_REFUND)
        self.assertEqual(compute_cancel_refund(Decimal("30000.00"), 120), Decimal("15000.00"))

    def test_no_show_and_forced_refund_strategies(self) -> None:
        self.assertEqual(NO_SHOW_FORFEIT.refund(Decimal("20000.00"), 0), Decimal("0.00"))
        self.assertEqual(FORCED_REFUND.refund(Decimal("20000.00"), 0), Decimal("20000.00"))

    def test_all_strategies_registered_by_name(self) -> None:
        self.assertEqual(
            set(REFUND_STRATEGIES),
            {
                "cancel-full-refund",
                "cancel-half-refund",
                "no-show-forfeit",
                "forced-refund",
            },
        )


class GuestTokenTests(unittest.TestCase):
    def test_guest_token_roundtrip(self) -> None:
        from app.security import make_guest_token, verify_guest_token

        started = datetime(2026, 12, 14, 10, 0, 0, tzinfo=timezone.utc)
        token = make_guest_token(42, started)

        self.assertTrue(verify_guest_token(42, started, token))
        self.assertFalse(verify_guest_token(42, started, "sai-token"))
        self.assertFalse(verify_guest_token(42, started, None))
        self.assertFalse(
            verify_guest_token(42, started + timedelta(minutes=1), token)
        )


if __name__ == "__main__":
    unittest.main()
