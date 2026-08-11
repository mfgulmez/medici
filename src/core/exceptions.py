from typing import Any


class MediciError(Exception):
    """Base exception for investment domain."""

    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_ERROR",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class DataFetchError(MediciError):
    """Raised when market data fetching fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(
            message=message,
            code="DATA_FETCH_ERROR",
            status_code=502,
            details=details,
        )


class MarketAdapterError(DataFetchError):
    """Raised when an external market adapter fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message=message, details=details)
        self.code = "MARKET_ADAPTER_ERROR"


class InsufficientFundsError(MediciError, ValueError):
    """Raised when there are insufficient funds for a trade."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(
            message=message,
            code="INSUFFICIENT_FUNDS",
            status_code=400,
            details=details,
        )


class InvalidTradeError(MediciError, ValueError):
    """Raised when trade parameters are invalid."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(
            message=message,
            code="INVALID_TRADE",
            status_code=400,
            details=details,
        )


class ConfigurationError(MediciError):
    """Raised for configuration related errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(
            message=message,
            code="CONFIG_ERROR",
            status_code=500,
            details=details,
        )


class StorageError(MediciError):
    """Raised for storage/database errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(
            message=message,
            code="STORAGE_ERROR",
            status_code=500,
            details=details,
        )


class NotificationError(MediciError):
    """Raised when notification delivery fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(
            message=message,
            code="NOTIFICATION_ERROR",
            status_code=502,
            details=details,
        )


class BacktestError(MediciError):
    """Raised when backtest calculation or data parsing fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(
            message=message,
            code="BACKTEST_ERROR",
            status_code=400,
            details=details,
        )


class ValidationError(MediciError):
    """Raised when domain validation fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=400,
            details=details,
        )

