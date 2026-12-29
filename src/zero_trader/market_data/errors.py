"""Domain-specific market-data errors."""


class MarketDataError(Exception):
    """Base exception for market-data operations."""


class DataValidationError(MarketDataError):
    """Raised when source data is malformed or inconsistent."""


class CacheError(MarketDataError):
    """Raised when cached market data cannot be read or written."""
