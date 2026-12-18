"""In-process observers of committed charging settlements."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SessionSettled:
    session_id: int
    charger_id: int
    reason: str
    ended_at: datetime


def log_settlement(event: SessionSettled) -> None:
    logger.info(
        "session_settled session_id=%d charger_id=%d reason=%s ended_at=%s",
        event.session_id, event.charger_id, event.reason, event.ended_at.isoformat(),
    )


_settlement_observers: dict[Callable[[SessionSettled], None], None] = {
    log_settlement: None,
}


def subscribe_to_settlements(observer: Callable[[SessionSettled], None]) -> Callable[[], None]:
    _settlement_observers[observer] = None

    def unsubscribe() -> None:
        _settlement_observers.pop(observer, None)

    return unsubscribe


def notify_settlement(event: SessionSettled) -> None:
    for observer in tuple(_settlement_observers):
        try:
            observer(event)
        except Exception:
            logger.exception("Session settlement observer failed")
