from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from zero_trader.domain import MarketBar
from zero_trader.intelligence.features import FeatureSchema, build_feature_rows
from zero_trader.intelligence.training import build_training_samples
from zero_trader.intelligence.walk_forward import WalkForwardEvaluator


def make_bars(count: int = 80) -> list[MarketBar]:
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    result = []
    price = Decimal("100")
    for index in range(count):
        # Deterministic alternating drift gives both positive and negative labels.
        change = Decimal("0.006") if (index // 8) % 2 == 0 else Decimal("-0.004")
        price *= Decimal("1") + change
        result.append(MarketBar(
            "BTCUSDT", start + timedelta(minutes=index), price,
            price * Decimal("1.002"), price * Decimal("0.998"),
            price, Decimal(100 + (index % 7) * 10),
        ))
    return result


def test_features_are_finite_and_have_stable_schema() -> None:
    rows = build_feature_rows(make_bars())
    assert len(rows) == 80
    assert len(rows[0].values) == 6
    assert rows[0].names == (
        "return_1", "ema_gap", "rsi", "realized_volatility", "atr_fraction", "volume_ratio"
    )
    assert all(value == value and abs(value) < 1e9 for row in rows for value in row.values)


def test_feature_builder_rejects_unsorted_bars() -> None:
    bars = make_bars(5)
    with pytest.raises(ValueError, match="strictly chronological"):
        build_feature_rows([bars[1], bars[0]])


def test_training_labels_exclude_unknown_future_horizon() -> None:
    bars = make_bars(30)
    samples = build_training_samples(bars, horizon=5)
    assert len(samples) == 25
    assert samples[-1].timestamp == bars[-6].timestamp


def test_walk_forward_uses_chronological_expanding_windows() -> None:
    class DummyModel:
        def fit(self, features, labels):
            self.fit_size = len(labels)
            self.majority = int(sum(labels) / len(labels) >= 0.5)

        def predict_probability(self, features):
            return 0.9 if self.majority else 0.1

    samples = build_training_samples(make_bars(80), horizon=3)
    results = WalkForwardEvaluator(initial_train_fraction=0.5, folds=3).evaluate(
        samples, DummyModel
    )
    assert len(results) == 3
    assert results[0].train_size < results[1].train_size < results[2].train_size


def test_model_rejects_single_class_training() -> None:
    from zero_trader.intelligence.model import SklearnProbabilityModel

    model = SklearnProbabilityModel()
    with pytest.raises(ValueError, match="both classes"):
        model.fit([[0.0, 1.0]], [1])


def test_sklearn_model_fits_and_returns_probability() -> None:
    from zero_trader.intelligence.model import SklearnProbabilityModel

    model = SklearnProbabilityModel()
    model.fit(
        [[0.0, 0.0], [0.1, 0.2], [0.9, 0.8], [1.0, 1.0]],
        [0, 0, 1, 1],
    )
    probability = model.predict_probability([0.95, 0.9])
    assert 0.0 <= probability <= 1.0
    assert probability > 0.5


def test_model_rejects_prediction_before_fit() -> None:
    from zero_trader.intelligence.model import SklearnProbabilityModel

    with pytest.raises(RuntimeError, match="must be fitted"):
        SklearnProbabilityModel().predict_probability([0.1, 0.2])


def test_regime_detector_returns_valid_regime() -> None:
    from zero_trader.intelligence.regime import MarketRegime, MarketRegimeDetector

    snapshot = MarketRegimeDetector().classify(make_bars(80))
    assert snapshot.regime in set(MarketRegime)
    assert snapshot.atr_fraction >= 0


def test_regime_detector_requires_history() -> None:
    from zero_trader.intelligence.regime import MarketRegimeDetector

    with pytest.raises(ValueError, match="history must not be empty"):
        MarketRegimeDetector().classify([])
