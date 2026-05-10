import time
from enum import Enum
from core.config import settings


class State(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    def __init__(self):
        self.state = State.CLOSED
        self.failures = 0
        self.last_failure_at: float = 0.0

    def is_open(self) -> bool:
        if self.state == State.OPEN:
            if time.time() - self.last_failure_at >= settings.CB_RECOVERY_TIMEOUT:
                self.state = State.HALF_OPEN
                return False
            return True
        return False

    def on_success(self):
        self.failures = 0
        self.state = State.CLOSED

    def on_failure(self):
        self.failures += 1
        self.last_failure_at = time.time()
        if self.failures >= settings.CB_FAILURE_THRESHOLD:
            self.state = State.OPEN

    def status(self) -> dict:
        return {"state": self.state.value, "failures": self.failures}


breaker = CircuitBreaker()
