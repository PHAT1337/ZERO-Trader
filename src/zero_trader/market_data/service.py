"""Market-data orchestration with optional local caching."""

from datetime import datetime, timezone

from zero_trader.domain import MarketBar
from zero_trader.market_data.base import HistoricalDataProvider
from zero_trader.market_data.cache import JsonlBarCache


class MarketDataService:
    """Validate requests, query a provider, and persist normalized results."""

    def __init__(
        self,
        provider: HistoricalDataProvider,
        cache: JsonlBarCache | None = None,
    ) -> None:
        self.provider = provider
        self.cache = cache

    def get_historical_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str = "1m",
        use_cache: bool = True,
    ) -> list[MarketBar]:
        if not symbol.strip():
            raise ValueError("symbol must not be empty")
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("start and end must be timezone-aware")
        if start > end:
            raise ValueError("start must not be after end")
        if not interval.strip():
            raise ValueError("interval must not be empty")

        start_utc, end_utc = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
        if use_cache and self.cache is not None:
            cached = self.cache.load(symbol, interval, start_utc, end_utc)
            if cached:
                return cached

        bars = self.provider.get_historical_bars(
            symbol.upper(), start_utc, end_utc, interval
        )
        normalized = sorted(bars, key=lambda bar: bar.timestamp)
        seen: set[datetime] = set()
        for bar in normalized:
            if bar.symbol.upper() != symbol.upper():
                raise ValueError("provider returned a bar for a different symbol")
            if not start_utc <= bar.timestamp.astimezone(timezone.utc) <= end_utc:
                raise ValueError("provider returned a bar outside the requested range")
            if bar.timestamp in seen:
                raise ValueError("provider returned duplicate timestamps")
            seen.add(bar.timestamp)

        if self.cache is not None:
            self.cache.save(symbol, interval, normalized, start_utc, end_utc)
        return normalized
