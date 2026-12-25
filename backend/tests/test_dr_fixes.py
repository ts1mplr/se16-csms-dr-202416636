"""Regression tests added during Developer Review (SE_16 / MSSV 202416636).

Covers:
- DR-F01: ``charger_service.set_offline`` must not count a reservation as
  refunded when ``settle_session`` overrides ``free_of_charge=False`` at or
  after the cutoff and refunds 0 VND.
- DR-F04: ``db.queries.users.add_balance`` must accumulate (``+=``) instead
  of overwriting ``user.balance``.

The tests run both inside Docker (with real FastAPI/SQLAlchemy) and on bare
Python 3.11+ without optional runtime dependencies.
"""

import ast
import importlib
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _load_services_with_fake_db():
    """Import real pricing/refund/session_service/charger_service with fake DB."""
    if "fastapi" not in sys.modules:
        fa = types.ModuleType("fastapi")

        class HTTPException(Exception):
            def __init__(self, status_code: int, detail: str = "") -> None:
                super().__init__(detail)
                self.status_code = status_code
                self.detail = detail

        fa.HTTPException = HTTPException
        fa.status = types.SimpleNamespace(HTTP_404_NOT_FOUND=404, HTTP_409_CONFLICT=409)
        sys.modules["fastapi"] = fa

    if "sqlalchemy" not in sys.modules:
        sa = types.ModuleType("sqlalchemy")
        sa.func = MagicMock()
        sa.select = MagicMock()
        sys.modules["sqlalchemy"] = sa
        sys.modules["sqlalchemy.ext"] = types.ModuleType("sqlalchemy.ext")
        sa_async = types.ModuleType("sqlalchemy.ext.asyncio")
        sa_async.AsyncSession = object
        sys.modules["sqlalchemy.ext.asyncio"] = sa_async

    # Replace app.db & app.services package init temporarily only if sqlalchemy is stubbed.
    saved = {}
    fake_db = types.ModuleType("app.db")

    class _FakeTx:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

    fake_db.transaction = lambda _db: _FakeTx()
    fake_db.AsyncSessionLocal = MagicMock()
    fake_db.queries = types.SimpleNamespace(
        chargers=types.SimpleNamespace(),
        sessions=types.SimpleNamespace(),
        reservations=types.SimpleNamespace(),
        users=types.SimpleNamespace(),
        payments=types.SimpleNamespace(),
    )
    fake_tx = types.ModuleType("app.db.transaction")
    fake_tx.after_commit = lambda _db, _cb: None
    fake_tx.transaction = fake_db.transaction
    fake_coord = types.ModuleType("app.db.queries.coordination")
    fake_coord.active_for_user = AsyncMock(return_value=None)
    fake_models = types.ModuleType("app.models")
    for name in ("Charger", "ChargingSession", "Reservation", "Station", "Transaction", "User"):
        setattr(fake_models, name, object)
    fake_ticker = types.ModuleType("app.services.ticker")
    fake_ticker.synchronize = AsyncMock(return_value=None)

    fake_app = types.ModuleType("app")
    fake_app.__path__ = [str(BACKEND_DIR / "app")]
    fake_services = types.ModuleType("app.services")
    fake_services.__path__ = [str(BACKEND_DIR / "app" / "services")]

    inject = {
        "app": fake_app,
        "app.db": fake_db,
        "app.db.transaction": fake_tx,
        "app.db.queries": types.ModuleType("app.db.queries"),
        "app.db.queries.coordination": fake_coord,
        "app.models": fake_models,
        "app.services": fake_services,
        "app.services.ticker": fake_ticker,
    }
    for key, mod in inject.items():
        if key in sys.modules:
            saved[key] = sys.modules[key]
        sys.modules[key] = mod

    for key in (
        "app.services.pricing",
        "app.services.refund",
        "app.services.session_events",
        "app.services.session_service",
        "app.services.charger_service",
    ):
        sys.modules.pop(key, None)

    session_service = importlib.import_module("app.services.session_service")
    charger_service = importlib.import_module("app.services.charger_service")
    return fake_db, session_service, charger_service, saved


class DeveloperReviewFixTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.db_mod, self.session_service, self.charger_service, self._saved = (
            _load_services_with_fake_db()
        )

    def tearDown(self) -> None:
        for key in (
            "app",
            "app.db",
            "app.db.transaction",
            "app.db.queries",
            "app.db.queries.coordination",
            "app.models",
            "app.services",
            "app.services.ticker",
            "app.services.pricing",
            "app.services.refund",
            "app.services.session_events",
            "app.services.session_service",
            "app.services.charger_service",
        ):
            sys.modules.pop(key, None)
        sys.modules.update(self._saved)

    async def _run_set_offline(self, elapsed_seconds: int):
        start = datetime(2026, 12, 26, 10, 0, 0, tzinfo=timezone.utc)
        account = types.SimpleNamespace(id=1, balance=Decimal("0"), bonus_seconds=0, paid_seconds=0)
        reserved = types.SimpleNamespace(
            id=10,
            user_id=1,
            charger_id=5,
            start_time=start,
            end_time=start + timedelta(hours=1),
            deposit_amount=Decimal("40000"),
            refund_amount=Decimal("0"),
            status="booked",
            price_per_hour=Decimal("40000"),
        )
        upcoming = types.SimpleNamespace(
            id=11,
            user_id=2,
            charger_id=5,
            start_time=start + timedelta(hours=1),
            end_time=start + timedelta(hours=2),
            deposit_amount=Decimal("40000"),
            refund_amount=Decimal("0"),
            status="booked",
            price_per_hour=Decimal("40000"),
        )
        session = types.SimpleNamespace(
            id=99,
            user_id=1,
            charger_id=5,
            reservation_id=10,
            start_time=start,
            end_time=None,
            processed_at=None,
            price_per_hour=Decimal("40000"),
            status="charging",
            total_amount=Decimal("0"),
            refund_amount=Decimal("0"),
            used_bonus=0,
            paid_seconds=0,
            earned_bonus=0,
            reason=None,
        )
        charger = types.SimpleNamespace(id=5, status="charging", status_reason=None)
        recorded = []
        db = types.SimpleNamespace(flush=AsyncMock(), refresh=AsyncMock())

        self.db_mod.queries.chargers.get_charger = AsyncMock(return_value=charger)
        self.db_mod.queries.sessions.get_active_by_charger = AsyncMock(return_value=session)
        self.db_mod.queries.reservations.get_reservation = AsyncMock(return_value=reserved)
        self.db_mod.queries.reservations.get_next_booked = AsyncMock(return_value=upcoming)
        self.db_mod.queries.reservations.list_booked_by_charger = AsyncMock(return_value=[])
        self.db_mod.queries.users.get_user = AsyncMock(return_value=account)
        self.db_mod.queries.payments.record = lambda *a, **kw: recorded.append((a, kw))

        class FakeDT(datetime):
            @classmethod
            def now(cls, tz=None):
                return start + timedelta(seconds=elapsed_seconds)

        orig_cs_dt = self.charger_service.datetime
        orig_ss_dt = self.session_service.datetime
        self.charger_service.datetime = FakeDT
        self.session_service.datetime = FakeDT
        try:
            _, stopped, refunded = await self.charger_service.set_offline(db, 5, "Mat dien")
        finally:
            self.charger_service.datetime = orig_cs_dt
            self.session_service.datetime = orig_ss_dt
        return session, recorded, stopped, refunded

    async def test_dr_f01_overdue_session_no_refund_not_counted(self) -> None:
        session, recorded, stopped, refunded = await self._run_set_offline(3605)
        self.assertEqual(stopped, 1)
        self.assertEqual(session.reason, "handover")
        self.assertEqual(session.refund_amount, 0)
        self.assertEqual(recorded, [])
        self.assertEqual(refunded, 0)

    async def test_dr_f01_fault_before_cutoff_counts_refund(self) -> None:
        session, recorded, stopped, refunded = await self._run_set_offline(1800)
        self.assertEqual(stopped, 1)
        self.assertEqual(session.reason, "fault")
        self.assertEqual(session.refund_amount, Decimal("40000"))
        self.assertEqual(len(recorded), 1)
        self.assertEqual(refunded, 1)

    async def test_dr_f04_add_balance_accumulates_signed_amounts(self) -> None:
        src = (BACKEND_DIR / "app" / "db" / "queries" / "users.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        ns = {"AsyncSession": object, "User": object, "Decimal": Decimal}
        for node in tree.body:
            if isinstance(node, ast.AsyncFunctionDef) and node.name == "add_balance":
                exec(compile(ast.Module(body=[node], type_ignores=[]), "users.py", "exec"), ns)
        user = types.SimpleNamespace(balance=Decimal("100000"))
        await ns["add_balance"](None, user, Decimal("50000"))
        self.assertEqual(user.balance, Decimal("150000"))
        await ns["add_balance"](None, user, Decimal("-20000"))
        self.assertEqual(user.balance, Decimal("130000"))


if __name__ == "__main__":
    unittest.main()
