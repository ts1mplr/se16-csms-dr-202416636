from datetime import datetime, timezone
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock

from app.db.transaction import after_commit, transaction
from app.services.session_events import (
    SessionSettled,
    notify_settlement,
    subscribe_to_settlements,
)


class SessionObserverTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = SimpleNamespace(
            info={}, commit=AsyncMock(), rollback=AsyncMock(), expire_all=Mock(),
        )
        self.event = SessionSettled(1, 2, "manual", datetime.now(timezone.utc))
        self.observer = Mock()
        self.unsubscribe = subscribe_to_settlements(self.observer)
        self.addCleanup(self.unsubscribe)

    async def test_observer_runs_after_commit_and_can_unsubscribe(self):
        self.db.commit.side_effect = self.observer.assert_not_called
        async with transaction(self.db):
            after_commit(self.db, lambda: notify_settlement(self.event))
        self.observer.assert_called_once_with(self.event)

        self.unsubscribe()
        self.db.commit.side_effect = None
        async with transaction(self.db):
            after_commit(self.db, lambda: notify_settlement(self.event))
        self.observer.assert_called_once()

    async def test_rollback_discards_notifications_before_session_reuse(self):
        after_commit(self.db, lambda: notify_settlement(self.event))
        self.db.commit.side_effect = RuntimeError("commit failure")
        with self.assertRaisesRegex(RuntimeError, "commit failure"):
            async with transaction(self.db):
                pass
        self.db.rollback.assert_awaited_once()

        self.db.commit.side_effect = None
        async with transaction(self.db):
            pass
        self.observer.assert_not_called()

    async def test_observer_failure_does_not_skip_other_subscribers(self):
        self.observer.side_effect = ValueError("observer failure")
        other = Mock()
        self.addCleanup(subscribe_to_settlements(other))
        with self.assertLogs("app.services.session_events", "ERROR"):
            async with transaction(self.db):
                after_commit(self.db, lambda: notify_settlement(self.event))
        other.assert_called_once_with(self.event)
        self.db.rollback.assert_not_awaited()
