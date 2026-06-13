from agent_adoption_kit import CircuitBreaker, BreakerState


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def advance(self, dt):
        self.t += dt


def test_starts_closed_and_allows_requests():
    cb = CircuitBreaker(clock=FakeClock())
    assert cb.state == BreakerState.CLOSED
    assert cb.allow_request()
    assert cb.autonomy_frozen is False


def test_trips_after_threshold_consecutive_failures():
    cb = CircuitBreaker(failure_threshold=3, clock=FakeClock())
    cb.record_failure()
    cb.record_failure()
    assert cb.state == BreakerState.CLOSED  # not yet
    cb.record_failure()
    assert cb.state == BreakerState.OPEN
    assert cb.autonomy_frozen is True
    assert cb.allow_request() is False


def test_success_resets_failure_count():
    cb = CircuitBreaker(failure_threshold=3, clock=FakeClock())
    cb.record_failure()
    cb.record_failure()
    cb.record_success()
    cb.record_failure()
    cb.record_failure()
    assert cb.state == BreakerState.CLOSED  # streak was broken


def test_half_open_after_cooldown_then_closes_on_success():
    clk = FakeClock()
    cb = CircuitBreaker(failure_threshold=1, cooldown_seconds=300, clock=clk)
    cb.record_failure()
    assert cb.state == BreakerState.OPEN
    assert cb.allow_request() is False

    clk.advance(300)
    assert cb.allow_request() is True
    assert cb.state == BreakerState.HALF_OPEN

    cb.record_success()
    assert cb.state == BreakerState.CLOSED


def test_half_open_failure_reopens():
    clk = FakeClock()
    cb = CircuitBreaker(failure_threshold=1, cooldown_seconds=300, clock=clk)
    cb.record_failure()
    clk.advance(300)
    cb.allow_request()  # -> HALF_OPEN
    cb.record_failure()  # trial failed
    assert cb.state == BreakerState.OPEN


def test_reset_is_the_kill_switch_counterpart():
    cb = CircuitBreaker(failure_threshold=1, clock=FakeClock())
    cb.record_failure()
    assert cb.state == BreakerState.OPEN
    cb.reset()
    assert cb.state == BreakerState.CLOSED
    assert cb.allow_request()


def test_invalid_config_rejected():
    import pytest

    with pytest.raises(ValueError):
        CircuitBreaker(failure_threshold=0)
    with pytest.raises(ValueError):
        CircuitBreaker(cooldown_seconds=-1)
