class InvestmentError(Exception):
    """Base exception for investment domain."""
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message

class DataFetchError(InvestmentError):
    """Raised when market data fetching fails."""
    pass

class InsufficientFundsError(InvestmentError):
    """Raised when there are insufficient funds for a trade."""
    pass

class InvalidTradeError(InvestmentError):
    """Raised when trade parameters are invalid."""
    pass

class ConfigurationError(InvestmentError):
    """Raised for configuration related errors."""
    pass

class StorageError(InvestmentError):
    """Raised for storage/database errors."""
    pass
