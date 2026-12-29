"""Provider contracts for historical and live market data."""

from collections.abc import Iterator
from datetime import datetime
from typing import Protocol

from zero_trader.domain import MarketBar


class HistoricalDataProvider(Protocol):
    """A provider that returns OHLCV bars for one symbol and time range."""

    def get_historical_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str,
    ) -> list[MarketBar]:
        """Return bars whose timestamps are within [start, end]."""


class LiveDataProvider(Protocol):
    """Optional streaming contract for providers that support live updates."""

    def stream_bars(self, symbol: str, interval: str) -> Iterator[MarketBar]:
        """Yield new bars as they become available."""
