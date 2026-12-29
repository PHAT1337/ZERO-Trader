# ZERO Trader

An experimental, modular algorithmic trading research platform.

> Safety-first: paper-trading only. The project does not connect to a live brokerage or place real orders.

## Current capabilities

- Typed OHLCV market-bar domain model using timezone-aware timestamps and Decimal prices.
- Provider protocol that keeps ingestion independent from a specific exchange or asset class.
- Historical CSV ingestion with symbol filtering, UTC normalization, chronological sorting, OHLCV validation, and duplicate detection.
- Atomic JSONL cache, scoped to the exact requested symbol, interval, and time window.
- Causal ML feature engineering (returns, EMA gap, RSI, realized volatility, ATR fraction, and volume ratio), plus a high-volatility / uptrend / downtrend / range regime detector.
- Future-horizon labels, optional scikit-learn logistic regression, probability-based strategy adapter, and expanding-window walk-forward evaluation.
- Market-data service that validates requests and provider responses.
- Paper broker and pre-trade risk controls.
- Paper portfolio accounting with stop-distance position sizing, per-position and total-exposure caps, daily realized-loss lockout, and realized/unrealized P&L.
- Historical paper-trading loop with next-bar-open simulated fills, deterministic event history, and portfolio snapshots.
- Event-driven backtesting with next-bar-open execution, fees, spread, slippage, equity curve, drawdown, and trade statistics.
- Deterministic strategy parameter grid search with a drawdown-penalized score and minimum-trade filter.
- Unit tests and GitHub Actions CI.

## Architecture

- `domain`: typed market, signal, order, and portfolio models.
- `market_data`: provider contracts, CSV provider, cache, validation, and orchestration.
- `backtesting`: next-bar execution simulator, cost model, portfolio valuation, and performance metrics.
- `intelligence`: causal feature engineering, training labels, optional ML model, and walk-forward evaluation.
- `risk`: pre-trade and daily risk controls.
- `portfolio`: paper cash, long-only positions, risk-based sizing, exposure limits, and P&L.
- `paper_trading`: historical paper execution loop and immutable run/event results.
- `dashboard`: terminal-friendly portfolio summary.
- `brokers`: paper broker implementation.
- `strategies`: strategy protocol and baseline example.
- `tests`: deterministic unit tests.

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
source .venv/bin/activate
pip install -e ".[dev,ml]"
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

## Backtesting

The backtesting engine is single-symbol and long-only. A strategy receives only bars strictly earlier than the bar used for execution; signals are filled at the next bar open, not at the signal bar close. The engine supports fractional quantities, allocation limits, fee rate, spread and slippage assumptions, and reports net equity, drawdown, closed-trade statistics, fills, and total fees. Open inventory is marked to the final close and is not forcibly liquidated; its unrealized P&L is included in final equity, while closed-trade statistics exclude it. Backtests require real, clean, chronological OHLCV data before results can be interpreted. The sample CSV is synthetic and is not a performance dataset.

Example:

```python
from datetime import datetime, timezone
from decimal import Decimal
from zero_trader.backtesting import BacktestConfig, BacktestEngine
from zero_trader.market_data import CsvHistoricalProvider
from zero_trader.strategies.baseline import MovingAverageBaseline

bars = CsvHistoricalProvider("your_real_bars.csv").get_historical_bars(
    "BTCUSDT", datetime(2025, 1, 1, tzinfo=timezone.utc),
    datetime(2025, 6, 1, tzinfo=timezone.utc), "1m"
)
config = BacktestConfig(
    initial_cash=Decimal("1000"), allocation_fraction=Decimal("0.25"),
    fee_rate=Decimal("0.001"), spread_bps=Decimal("5"), slippage_bps=Decimal("5")
)
result = BacktestEngine(config).run(bars, MovingAverageBaseline(5, 20))
print(result.net_return, result.max_drawdown, result.total_fees)
```

## Strategy comparison

`compare_strategies` runs fresh strategy instances against the exact same chronological bars and shared `BacktestConfig`, including identical capital allocation, fees, spread, and slippage. Results are ranked by net return, with maximum drawdown as a tie-breaker. `format_comparison_report` prints comparable return, P&L, drawdown, trade count, win rate, and fees. This helper does not train models or create a holdout split: fit ML models only on data strictly before the evaluation window, then compare them with simple baselines on the same untouched evaluation bars.

Example:

```python
from decimal import Decimal
from zero_trader.backtesting import BacktestConfig, compare_strategies, format_comparison_report
from zero_trader.intelligence import MLProbabilityStrategy, SklearnProbabilityModel
from zero_trader.strategies.baseline import MovingAverageBaseline

# Fit the model on an earlier training segment, not on evaluation_bars.
model = SklearnProbabilityModel()
model.fit(training_features, training_labels)
comparison = compare_strategies(
    evaluation_bars,
    {
        "moving_average": lambda: MovingAverageBaseline(5, 20),
        "ml_probability": lambda: MLProbabilityStrategy(model),
    },
    BacktestConfig(fee_rate=Decimal("0.001"), spread_bps=Decimal("5"), slippage_bps=Decimal("5")),
)
print(format_comparison_report(comparison))
```

## Strategy optimization

`StrategyOptimizer` evaluates a bounded parameter grid against a supplied training window and ranks configurations by net return minus a configurable drawdown penalty. It can reject configurations with too few closed trades. The optimizer is a research aid, not a guarantee of future performance: parameter selection on a dataset creates selection bias. Always choose parameters on an earlier training segment, then evaluate the selected configuration once on a later untouched out-of-sample segment. Do not repeatedly tune against that holdout.

## Intelligence / ML research

Install the optional model dependency with `pip install -e ".[dev,ml]"`. Feature engineering uses only the current and previous bars. Training labels look forward by a configurable horizon, and the final horizon rows are excluded because their outcomes are not yet known. The walk-forward evaluator uses expanding chronological training windows; it never shuffles observations. The initial classifier is regularized scikit-learn logistic regression, selected as a transparent and reproducible baseline before trying more complex models.

The ML strategy adapter emits long/flat signals from configurable probability thresholds. It is not automatically wired to live execution. Probability is not a calibrated guarantee of return, and classification accuracy alone is not evidence of a profitable strategy. Candidate models must be compared against no-trade and simple baselines using cost-aware backtests on genuinely out-of-sample data.

Example:

```python
from decimal import Decimal
from zero_trader.intelligence import (
    SklearnProbabilityModel, WalkForwardEvaluator, build_training_samples,
)

samples = build_training_samples(bars, horizon=5, required_move=Decimal("0.003"))
folds = WalkForwardEvaluator(initial_train_fraction=0.6, folds=3).evaluate(
    samples, SklearnProbabilityModel
)
for fold in folds:
    print(fold.accuracy, fold.precision, fold.recall, fold.test_size)
```

## Portfolio and risk limits

The paper portfolio starts with configurable quote-currency cash (default 1,000 units; currency is not assumed). Position size is bounded by stop-distance risk, a 20% per-position notional cap, and a 60% total-exposure cap. A 3% daily realized-loss limit blocks new position sizing until the daily counter is reset. These are simulation guardrails, not a guarantee against loss; fees must be passed on fills and stop prices are sizing inputs, not guaranteed execution prices.

## Historical paper trading

The `PaperTradingEngine` accepts chronological bars and a strategy. A signal formed from a completed bar is executed at the next bar's open, never at the signal bar's close; fill timestamps use that historical execution bar. The engine records simulated fills and portfolio snapshots and rejects mixed-symbol or out-of-order input. `write_run_journal` persists a run as JSONL and `read_run_journal` loads its records; `render_run_report` prints final account metrics, an equity sparkline, and the simulated fills. Journals contain simulation results only. The engine does not poll an exchange, persist credentials, or submit live orders.

```python
from zero_trader.dashboard import render_dashboard
from zero_trader.paper_trading import PaperTradingEngine
from zero_trader.portfolio import PortfolioManager
from zero_trader.strategies.baseline import MovingAverageBaseline

portfolio = PortfolioManager(initial_cash=Decimal("1000"))
result = PaperTradingEngine(portfolio=portfolio).run(
    historical_bars, MovingAverageBaseline(fast_window=5, slow_window=20)
)
print(render_dashboard(result.final_snapshot, quote_currency="USD"))
print(f"Paper fills: {len(result.events)}")
```

`PaperTradingEngine` defaults to a 2% stop-distance input for sizing. This is not an actual stop order and does not guarantee a maximum loss; gaps, fees, slippage, and liquidity can increase losses. Supply realistic costs and validate on untouched data.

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
4. ML feature pipeline and walk-forward evaluation. **Initial pipeline implemented.**
5. Optional broker adapter only after explicit design and risk review.

This project is for software engineering and research, not investment advice. Trading can result in losses.


### Chronological ML experiment

Use the experiment runner to fit a probability model on an earlier training segment
and compare it with baseline strategies on a later, untouched test segment. Training
labels are created only from the training segment; optional warmup bars provide
causal feature history during evaluation but are never traded.

```python
from zero_trader.intelligence import run_chronological_experiment, SklearnProbabilityModel
from zero_trader.strategies.baseline import MovingAverageBaseline

experiment = run_chronological_experiment(
    bars,
    baseline_factories={"moving_average": MovingAverageBaseline},
    model_factory=SklearnProbabilityModel,
    train_fraction=0.70,
    horizon=5,
    warmup_bars=50,
)
print(experiment.train_start, experiment.train_end)
print(experiment.test_start, experiment.test_end)
print(experiment.comparison)
```

This is a chronological holdout, not a guarantee of future performance. Keep model
selection and threshold tuning separate from the final test period to avoid
overfitting. All evaluation remains simulated; no live orders are sent.
