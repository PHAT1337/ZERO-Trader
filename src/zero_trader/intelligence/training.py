"""Chronological supervised-label construction."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from collections.abc import Sequence

from zero_trader.domain import MarketBar
from zero_trader.intelligence.features import FeatureRow, FeatureSchema, build_feature_rows


@dataclass(frozen=True, slots=True)
class TrainingSample:
    timestamp: datetime
    features: tuple[float, ...]
    label: int


def build_training_samples(
    bars: Sequence[MarketBar],
    horizon: int = 5,
    required_move: Decimal = Decimal("0.003"),
    schema: FeatureSchema | None = None,
) -> list[TrainingSample]:
    """Label each feature row by future close return over horizon bars.

    The final horizon rows are omitted because their outcome is unknown. Features
    at index i use bars no later than i; labels use only bars after i.
    """
    if horizon < 1:
        raise ValueError("horizon must be at least 1")
    if required_move < 0:
        raise ValueError("required_move must not be negative")
    features: list[FeatureRow] = build_feature_rows(bars, schema)
    samples: list[TrainingSample] = []
    for index in range(0, len(bars) - horizon):
        start_price = bars[index].close
        future_price = bars[index + horizon].close
        future_return = future_price / start_price - Decimal("1")
        label = int(future_return > required_move)
        samples.append(TrainingSample(features[index].timestamp, features[index].values, label))
    return samples
