# ZERO Trader

An experimental, modular algorithmic trading research platform.

> Safety-first: paper-trading only. The project does not connect to a live brokerage or place real orders.

## Current capabilities

- Typed OHLCV market-bar domain model using timezone-aware timestamps and Decimal prices.
- Provider protocol that keeps ingestion independent from a specific exchange or asset class.
- Historical CSV ingestion with symbol filtering, UTC normalization, chronological sorting, OHLCV validation, and duplicate detection.
- Atomic JSONL cache, scoped to the exact requested symbol, interval, and time window.
- Market-data service that validates requests and provider responses.
- Paper broker and pre-trade risk controls.
- Unit tests and GitHub Actions CI.

## Architecture

- `domain`: typed market, signal, order, and portfolio models.
- `market_data`: provider contracts, CSV provider, cache, validation, and orchestration.
- `risk`: pre-trade and daily risk controls.
- `brokers`: paper broker implementation.
- `strategies`: strategy protocol and baseline example.
- `tests`: deterministic unit tests.

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
source .venv/bin/activate
pip install -e ".[dev]"
pytest
python -m zero_trader
```

## Load historical OHLCV from CSV

CSV headers required: `timestamp,open,high,low,close,volume`. An optional `symbol` column can contain multiple instruments. Naive timestamps are treated as UTC; timezone-aware timestamps are converted to UTC.

```python
from datetime import datetime, timezone
from pathlib import Path

from zero_trader.market_data import CsvHistoricalProvider, JsonlBarCache, MarketDataService

provider = CsvHistoricalProvider(Path("examples/sample_ohlcv.csv"))
cache = JsonlBarCache("data/cache")
market_data = MarketDataService(provider, cache)

bars = market_data.get_historical_bars(
    symbol="BTCUSD",
    start=datetime(2026, 1, 1, tzinfo=timezone.utc),
    end=datetime(2026, 1, 2, tzinfo=timezone.utc),
    interval="1m",
)
print(f"Loaded {len(bars)} bars; latest close: {bars[-1].close if bars else 'n/a'}")
```

The included CSV is synthetic example data for testing the ingestion pipeline. It is not live or historical exchange data and must not be used to infer trading performance.

## Provider integration boundary

The market-data engine is asset-class agnostic. A real-time exchange/broker adapter is intentionally not selected yet: the correct implementation depends on whether the project targets crypto, equities, forex, or indices, and on the provider's API, licensing, rate limits, and market-data terms. Implementations can satisfy `HistoricalDataProvider` and, where supported, `LiveDataProvider` without changing the service or strategy layer.

## Safety defaults

- Paper execution only.
- No exchange credentials required.
- No live order-routing implementation.
- Reject invalid orders and enforce configured risk limits.
- No leverage or short selling in the initial paper broker.

## Roadmap

1. Market-data foundation: provider contracts, CSV ingestion, validation, and local cache. **Implemented.**
2. Select an asset class and integrate its historical/live data provider.
3. Backtesting engine and realistic fees/slippage.
4. ML feature pipeline and walk-forward evaluation.
5. Optional broker adapter only after explicit design and risk review.

This project is for software engineering and research, not investment advice. Trading can result in losses.
