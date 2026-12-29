from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from zero_trader.backtesting import BacktestConfig
from zero_trader.domain import MarketBar, Signal, SignalAction
from zero_trader.intelligence.experiment import run_chronological_experiment


def make_bars(count: int = 100) -> list[MarketBar]:
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    price = Decimal("100")
    result = []
    for index in range(count):
        change = Decimal("0.01") if (index // 10) % 2 == 0 else Decimal("-0.008")
        price *= Decimal("1") + change
        result.append(MarketBar(
            "BTCUSDT", start + timedelta(minutes=index), price,
            price * Decimal("1.002"), price * Decimal("0.998"),
            price, Decimal("100"),
        ))
    return result


class DummyModel:
    def fit(self, features, labels):
        self.fit_count = len(labels)
        self.label_set = set(labels)

    def predict_probability(self, features):
        return 0.9


class FlatStrategy:
    def generate_signal(self, history):
        latest = history[-1]
        return Signal(latest.symbol, SignalAction.HOLD, Decimal("0"),
                      "flat", latest.timestamp)


def test_experiment_trains_before_test_and_excludes_warmup_from_trading():
    bars = make_bars()
    result = run_chronological_experiment(
        bars,
        {"flat": FlatStrategy},
        DummyModel,
        train_fraction=0.7,
        horizon=3,
        warmup_bars=12,
        config=BacktestConfig(initial_cash=Decimal("1000")),
    )
    assert result.train_end < result.test_start
    assert result.training_samples == 67
    assert result.test_bars == 30
    assert result.warmup_bars == 12
    ml = next(row.result for row in result.comparison.rows if row.name == "ml_probability")
    assert ml.equity_curve[0].timestamp == result.test_start
    assert all(fill.timestamp >= result.test_start for fill in ml.fills)


def test_experiment_rejects_invalid_split_and_one_class_training():
    with pytest.raises(ValueError, match="train_fraction"):
        run_chronological_experiment(make_bars(), {"flat": FlatStrategy}, DummyModel,
                                     train_fraction=1.0)
    rising = make_bars()
    price = Decimal("100")
    for index, bar in enumerate(rising):
        price *= Decimal("1.01")
        rising[index] = MarketBar(
            bar.symbol, bar.timestamp, price, price * Decimal("1.002"),
            price * Decimal("0.998"), price, bar.volume,
        )
    with pytest.raises(ValueError, match="both label classes"):
        run_chronological_experiment(rising, {"flat": FlatStrategy}, DummyModel,
                                     horizon=2, required_move=Decimal("0"))


def test_backtest_warmup_is_visible_but_never_traded():
    from zero_trader.backtesting import BacktestEngine

    bars = make_bars(8)
    warmup = bars[:5]
    evaluation = bars[5:]

    class BuyOnFirstEvaluationSignal:
        def __init__(self):
            self.histories = []

        def generate_signal(self, history):
            self.histories.append(tuple(bar.timestamp for bar in history))
            latest = history[-1]
            action = SignalAction.BUY if len(self.histories) == 1 else SignalAction.HOLD
            return Signal(latest.symbol, action, Decimal("1"), "warmup-test", latest.timestamp)

    strategy = BuyOnFirstEvaluationSignal()
    result = BacktestEngine().run(evaluation, strategy, warmup_bars=warmup)

    assert strategy.histories[0] == tuple(bar.timestamp for bar in bars[:6])
    assert result.equity_curve[0].timestamp == evaluation[0].timestamp
    assert all(fill.timestamp >= evaluation[0].timestamp for fill in result.fills)
    assert result.fills[0].timestamp == evaluation[1].timestamp
