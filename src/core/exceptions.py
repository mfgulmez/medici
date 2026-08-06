class MediciError(Exception):
    """Base exception for investment domain."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class DataFetchError(MediciError):
    """Raised when market data fetching fails."""

    pass


class InsufficientFundsError(MediciError):
    """Raised when there are insufficient funds for a trade."""

    pass


class InvalidTradeError(MediciError):
    """Raised when trade parameters are invalid."""

    pass


class ConfigurationError(MediciError):
    """Raised for configuration related errors."""

    pass


class StorageError(MediciError):
    """Raised for storage/database errors."""

    pass
