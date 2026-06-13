"""Nygard-style circuit breaker for progressive autonomy.

Progressive autonomy is only safe if it can stop itself. This is the safety
net behind the trust tiers: if auto-actions fail repeatedly, the breaker
trips, autonomy freezes, and the system comes back to a human instead of
flailing. After a cooldown it allows a single trial call (half-open); one
success closes it, one failure re-opens it.

Inspired by the circuit breaker in Michael Nygard's *Release It!* and the
autonomy loop in the open-source `ralph-claude-code` autonomous dev loop
(repeated-failure halt + progressive trust), which were the reference patterns
this primitive was distilled from.

Pure logic + a monotonic clock injection point so tests stay network-free and
time-free.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional


class BreakerState(str, Enum):
    CLOSED = "closed"        # healthy, calls allowed
    OPEN = "open"            # tripped, autonomy frozen
    HALF_OPEN = "half_open"  # cooldown elapsed, one trial call allowed


@dataclass
class CircuitBreaker:
    """A minimal three-state circuit breaker.

    Parameters
    ----------
    failure_threshold:
        Consecutive failures that trip the breaker. The reference autonomy
        spec halts after 3 consecutive auto-action failures.
    cooldown_seconds:
        How long to stay OPEN before allowing a single half-open trial.
    clock:
        Callable returning a monotonic float (seconds). Injected so tests can
        advance time deterministically.
    """

    failure_threshold: int = 3
    cooldown_seconds: float = 300.0
    clock: Callable[[], float] = None  # type: ignore[assignment]

    state: BreakerState = BreakerState.CLOSED
    consecutive_failures: int = 0
    opened_at: Optional[float] = None

    def __post_init__(self) -> None:
        if self.failure_threshold < 1:
            raise ValueError("failure_threshold must be >= 1")
        if self.cooldown_seconds < 0:
            raise ValueError("cooldown_seconds must be >= 0")
        if self.clock is None:
            import time

            self.clock = time.monotonic

    @property
    def autonomy_frozen(self) -> bool:
        """True when autonomy is currently frozen (breaker effectively open)."""
        return self.allow_request() is False

    def allow_request(self) -> bool:
        """Whether an autonomous request may be attempted right now.

        Side effect: transitions OPEN -> HALF_OPEN once the cooldown elapses.
        """
        if self.state == BreakerState.CLOSED:
            return True
        if self.state == BreakerState.HALF_OPEN:
            return True
        # OPEN: check cooldown
        assert self.opened_at is not None
        if self.clock() - self.opened_at >= self.cooldown_seconds:
            self.state = BreakerState.HALF_OPEN
            return True
        return False

    def record_success(self) -> None:
        """Record a successful auto-action. Closes a half-open breaker."""
        self.consecutive_failures = 0
        self.state = BreakerState.CLOSED
        self.opened_at = None

    def record_failure(self) -> None:
        """Record a failed auto-action. May trip the breaker.

        A failure while HALF_OPEN immediately re-opens the breaker (the trial
        call did not prove recovery).
        """
        if self.state == BreakerState.HALF_OPEN:
            self._trip()
            return
        self.consecutive_failures += 1
        if self.consecutive_failures >= self.failure_threshold:
            self._trip()

    def reset(self) -> None:
        """Operator kill-switch counterpart: force the breaker closed."""
        self.consecutive_failures = 0
        self.state = BreakerState.CLOSED
        self.opened_at = None

    def _trip(self) -> None:
        self.state = BreakerState.OPEN
        self.opened_at = self.clock()
