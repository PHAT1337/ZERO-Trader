"""Leakage-aware chronological ML experiment orchestration."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from zero_trader.backtesting.comparison import StrategyComparisonResult, compare_strategies
from zero_trader.backtesting.models import BacktestConfig
from zero_trader.domain import MarketBar
from zero_trader.intelligence.features import FeatureSchema
from zero_trader.intelligence.model import ProbabilityModel
from zero_trader.intelligence.strategy import MLProbabilityStrategy
from zero_trader.intelligence.training import TrainingSample, build_training_samples
from zero_trader.strategies.base import Strategy


@dataclass(frozen=True, slots=True)
class ChronologicalExperimentResult:
    """Model fit and out-of-sample comparison metadata."""

    comparison: StrategyComparisonResult
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    training_samples: int
    test_bars: int
    warmup_bars: int


def run_chronological_experiment(
    bars: Sequence[MarketBar],
    baseline_factories: Mapping[str, Callable[[], Strategy]],
    model_factory: Callable[[], ProbabilityModel],
    *,
    train_fraction: float = 0.7,
    horizon: int = 5,
    required_move: Decimal = Decimal("0.003"),
    warmup_bars: int = 50,
    buy_threshold: float = 0.62,
    sell_threshold: float = 0.42,
    schema: FeatureSchema | None = None,
    config: BacktestConfig | None = None,
) -> ChronologicalExperimentResult:
    """Fit on the chronological training segment and compare only on held-out bars.

    Training labels are built from training bars only, so their future horizon
    cannot cross the train/test boundary. The tail of training data is supplied
    as non-trading warmup history to preserve causal rolling features in test.
    """
    if not 0.5 <= train_fraction < 1.0:
        raise ValueError("train_fraction must be in [0.5, 1)")
    if warmup_bars < 0:
        raise ValueError("warmup_bars must not be negative")
    if horizon < 1:
        raise ValueError("horizon must be at least 1")
    if len(bars) < 4:
        raise ValueError("at least four bars are required")
    symbol = bars[0].symbol
    previous = None
    for bar in bars:
        if bar.symbol != symbol:
            raise ValueError("experiment bars must contain exactly one symbol")
        if previous is not None and bar.timestamp <= previous:
            raise ValueError("experiment bars must be strictly chronological")
        previous = bar.timestamp

    split = int(len(bars) * train_fraction)
    train = bars[:split]
    test = bars[split:]
    if len(train) <= horizon or len(test) < 2:
        raise ValueError("train/test split is too small for the label horizon and backtest")

    samples: list[TrainingSample] = build_training_samples(
        train, horizon=horizon, required_move=required_move, schema=schema
    )
    if len({sample.label for sample in samples}) < 2:
        raise ValueError("training segment must contain both label classes")

    model = model_factory()
    model.fit([sample.features for sample in samples], [sample.label for sample in samples])

    factories: dict[str, Callable[[], Strategy]] = dict(baseline_factories)
    if "ml_probability" in factories:
        raise ValueError("baseline name 'ml_probability' is reserved")
    factories["ml_probability"] = lambda: MLProbabilityStrategy(
        model, buy_threshold=buy_threshold, sell_threshold=sell_threshold, schema=schema
    )
    warmup = train[-warmup_bars:] if warmup_bars else ()
    comparison = compare_strategies(
        test, factories, config=config, warmup_bars=warmup
    )
    return ChronologicalExperimentResult(
        comparison=comparison,
        train_start=train[0].timestamp,
        train_end=train[-1].timestamp,
        test_start=test[0].timestamp,
        test_end=test[-1].timestamp,
        training_samples=len(samples),
        test_bars=len(test),
        warmup_bars=len(warmup),
    )
