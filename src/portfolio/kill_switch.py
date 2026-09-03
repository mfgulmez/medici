from __future__ import annotations

import threading
from datetime import UTC, datetime

from src.core.models import KillSwitchState


class KillSwitchManager:
    """
    Thread-safe, atomic emergency kill-switch manager for live order execution.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._state = KillSwitchState(is_tripped=False)

    def is_tripped(self) -> bool:
        """Returns True if kill-switch is currently active."""
        with self._lock:
            return self._state.is_tripped

    def trip(
        self,
        reason: str = "Manual emergency trip",
        tripped_by: str | None = None,
    ) -> KillSwitchState:
        """Trip the kill switch to block order execution."""
        with self._lock:
            self._state = KillSwitchState(
                is_tripped=True,
                tripped_at=datetime.now(UTC),
                tripped_by=tripped_by,
                reason=reason,
            )
            return self._state

    def reset(self) -> KillSwitchState:
        """Reset the kill switch back to normal operations."""
        with self._lock:
            self._state = KillSwitchState(is_tripped=False)
            return self._state

    def get_state(self) -> KillSwitchState:
        """Return the current kill switch state snapshot."""
        with self._lock:
            return self._state
