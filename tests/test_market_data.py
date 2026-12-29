from datetime import datetime, timezone
from decimal import Decimal

import pytest

from zero_trader.market_data.cache import JsonlBarCache
from zero_trader.market_data.csv_provider import CsvHistoricalProvider
from zero_trader.market_data.errors import DataValidationError
from zero_trader.market_data.service import MarketDataService


START = datetime(2026, 1, 1, tzinfo=timezone.utc)
END = datetime(2026, 1, 1, 0, 2, tzinfo=timezone.utc)


def write_csv(path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def test_csv_provider_parses_sorts_and_filters_rows(tmp_path) -> None:
    path = tmp_path / "bars.csv"
    write_csv(
        path,
        "timestamp,symbol,open,high,low,close,volume\n"
        "2026-01-01T00:01:00Z,BTCUSD,10,12,9,11,5\n"
        "2026-01-01T00:00:00Z,BTCUSD,9,11,8,10,4\n"
        "2026-01-01T00:03:00Z,BTCUSD,11,13,10,12,6\n"
        "2026-01-01T00:00:00Z,ETHUSD,20,22,19,21,8\n",
    )
    bars = CsvHistoricalProvider(path).get_historical_bars("BTCUSD", START, END)
    assert len(bars) == 2
    assert bars[0].close == Decimal("10")
    assert bars[1].timestamp > bars[0].timestamp


def test_csv_provider_rejects_duplicate_timestamps(tmp_path) -> None:
    path = tmp_path / "bars.csv"
    row = "2026-01-01T00:00:00Z,BTCUSD,9,11,8,10,4\n"
    write_csv(path, "timestamp,symbol,open,high,low,close,volume\n" + row + row)
    with pytest.raises(DataValidationError, match="duplicate timestamp"):
        CsvHistoricalProvider(path).get_historical_bars("BTCUSD", START, END)


def test_csv_provider_rejects_invalid_ohlc(tmp_path) -> None:
    path = tmp_path / "bars.csv"
    write_csv(
        path,
        "timestamp,open,high,low,close,volume\n"
        "2026-01-01T00:00:00Z,10,9,8,11,2\n",
    )
    with pytest.raises(DataValidationError, match="high must be"):
        CsvHistoricalProvider(path).get_historical_bars("BTCUSD", START, END)


def test_cache_round_trip_and_range_filter(tmp_path) -> None:
    path = tmp_path / "bars.csv"
    write_csv(
        path,
        "timestamp,open,high,low,close,volume\n"
        "2026-01-01T00:00:00Z,9,11,8,10,4\n"
        "2026-01-01T00:01:00Z,10,12,9,11,5\n",
    )
    bars = CsvHistoricalProvider(path).get_historical_bars("BTCUSD", START, END)
    cache = JsonlBarCache(tmp_path / "cache")
    cache.save("BTCUSD", "1m", bars, START, END)
    loaded = cache.load("BTCUSD", "1m", START, START)
    assert len(loaded) == 1
    assert loaded[0] == bars[0]


def test_service_uses_cache_after_first_provider_read(tmp_path) -> None:
    path = tmp_path / "bars.csv"
    write_csv(
        path,
        "timestamp,open,high,low,close,volume\n"
        "2026-01-01T00:00:00Z,9,11,8,10,4\n",
    )

    class CountingProvider:
        calls = 0

        def get_historical_bars(self, symbol, start, end, interval):
            self.calls += 1
            return CsvHistoricalProvider(path).get_historical_bars(symbol, start, end, interval)

    provider = CountingProvider()
    service = MarketDataService(provider, JsonlBarCache(tmp_path / "cache"))
    assert len(service.get_historical_bars("BTCUSD", START, END)) == 1
    assert len(service.get_historical_bars("BTCUSD", START, END)) == 1
    assert provider.calls == 1


def test_service_rejects_naive_datetime(tmp_path) -> None:
    service = MarketDataService(CsvHistoricalProvider(tmp_path / "missing.csv"))
    with pytest.raises(ValueError, match="timezone-aware"):
        service.get_historical_bars("BTCUSD", datetime(2026, 1, 1), END)
