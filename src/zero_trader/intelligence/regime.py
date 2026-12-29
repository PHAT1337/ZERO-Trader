"""Causal heuristic market-regime classification."""

from dataclasses import dataclass
from enum import StrEnum
from collections.abc import Sequence

from zero_trader.domain import MarketBar
from zero_trader.intelligence.features import FeatureSchema, build_feature_rows


class MarketRegime(StrEnum):
    TREND_UP = "trend_up"
    TREND_DOWN = "trend_down"
    RANGE = "range"
    HIGH_VOLATILITY = "high_volatility"


@dataclass(frozen=True, slots=True)
class RegimeSnapshot:
    regime: MarketRegime
    ema_gap: float
    realized_volatility: float
    atr_fraction: float


class MarketRegimeDetector:
    """Classify the latest bar using only data available through that bar."""

    def __init__(
        self,
        trend_threshold: float = 0.002,
        high_volatility_threshold: float = 0.012,
        schema: FeatureSchema | None = None,
    ) -> None:
        if trend_threshold <= 0 or high_volatility_threshold <= 0:
            raise ValueError("regime thresholds must be positive")
        self.trend_threshold = trend_threshold
        self.high_volatility_threshold = high_volatility_threshold
        self.schema = schema or FeatureSchema()

    def classify(self, history: Sequence[MarketBar]) -> RegimeSnapshot:
        if not history:
            raise ValueError("history must not be empty")
        row = build_feature_rows(history, self.schema)[-1]
        _, ema_gap, _, volatility, atr_fraction, _ = row.values
        if volatility >= self.high_volatility_threshold:
            regime = MarketRegime.HIGH_VOLATILITY
        elif ema_gap >= self.trend_threshold:
            regime = MarketRegime.TREND_UP
        elif ema_gap <= -self.trend_threshold:
            regime = MarketRegime.TREND_DOWN
        else:
            regime = MarketRegime.RANGE
        return RegimeSnapshot(regime, ema_gap, volatility, atr_fraction)
