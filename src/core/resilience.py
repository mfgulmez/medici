import enum
import functools
import logging
import random
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Any, Generic, TypeVar

from src.core.exceptions import MediciError

_logger = logging.getLogger(__name__)

class CircuitState(enum.Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

class CircuitBreakerOpenError(MediciError):
    """Exception raised when a circuit breaker is open."""

    def __init__(self, message: str = "Circuit breaker is OPEN"):
        super().__init__(
            message=message,
            code="CIRCUIT_BREAKER_OPEN",
            status_code=503,
        )


class CircuitBreaker:
    """A circuit breaker to protect against cascading failures."""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: type[Exception] = Exception
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time = 0.0
        
    @contextmanager
    def guard(self) -> Iterator[None]:
        """Context manager to protect a block of code."""
        if self.state == CircuitState.OPEN:
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = CircuitState.HALF_OPEN
            else:
                raise CircuitBreakerOpenError("Circuit breaker is OPEN")
                
        try:
            yield
        except self.expected_exception as e:
            self._record_failure()
            raise e
        else:
            self._record_success()
            
    def _record_failure(self) -> None:
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
            
    def _record_success(self) -> None:
        self.failure_count = 0
        self.state = CircuitState.CLOSED

T = TypeVar('T')

def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 10.0,
    exceptions: tuple[type[Exception], ...] = (Exception,)
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Decorator that retries a function with exponential backoff and jitter."""
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_retries:
                        raise e
                    
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    jitter = random.uniform(0, 0.1 * delay)
                    sleep_time = delay + jitter
                    
                    func_name = getattr(func, "__name__", str(func))
                    _logger.warning(
                        f"Retry {attempt + 1}/{max_retries} for {func_name} "
                        f"after {sleep_time:.2f}s due to: {e}"
                    )
                    time.sleep(sleep_time)
            raise RuntimeError("Unreachable")
        return wrapper
    return decorator

class StaleCacheEntry(Generic[T]):
    """A cache entry that tracks its own freshness."""
    
    def __init__(self, data: T, ttl_seconds: float):
        self.data = data
        self.ttl_seconds = ttl_seconds
        self.created_at = datetime.now()
        
    @property
    def is_stale(self) -> bool:
        """Check if the cache entry has expired."""
        return datetime.now() > self.created_at + timedelta(seconds=self.ttl_seconds)


def sqlite_retry(max_retries: int = 3, base_delay: float = 0.1) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator that retries SQLite write operations on database lock errors."""
    import sqlite3

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except sqlite3.OperationalError as e:
                    if "database is locked" in str(e) and attempt < max_retries - 1:
                        delay = base_delay * (2 ** attempt)
                        func_name = getattr(func, "__name__", str(func))
                        _logger.warning(
                            f"SQLite locked on {func_name}, retry {attempt + 1}/{max_retries} "
                            f"after {delay:.1f}s"
                        )
                        time.sleep(delay)
                    else:
                        raise
        return wrapper
    return decorator

