"""A probability-threshold strategy adapter for the existing backtester."""

from decimal import Decimal
from collections.abc import Sequence

from zero_trader.domain import MarketBar, Signal, SignalAction
from zero_trader.intelligence.features import FeatureSchema, build_feature_rows
from zero_trader.intelligence.model import ProbabilityModel


class MLProbabilityStrategy:
    """Convert a fitted model's up-move probability into long/flat signals."""

    def __init__(
        self,
        model: ProbabilityModel,
        buy_threshold: float = 0.62,
        sell_threshold: float = 0.42,
        schema: FeatureSchema | None = None,
    ) -> None:
        if not 0.5 < buy_threshold <= 1.0:
            raise ValueError("buy_threshold must be in (0.5, 1]")
        if not 0.0 <= sell_threshold < 0.5 or sell_threshold >= buy_threshold:
            raise ValueError("sell_threshold must be in [0, 0.5) and below buy_threshold")
        self.model = model
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold
        self.schema = schema or FeatureSchema()

    def generate_signal(self, history: Sequence[MarketBar]) -> Signal:
        if not history:
            raise ValueError("history must not be empty")
        latest = history[-1]
        rows = build_feature_rows(history, self.schema)
        probability = self.model.predict_probability(rows[-1].values)
        if probability >= self.buy_threshold:
            action = SignalAction.BUY
            reason = "ml_probability_buy"
        elif probability <= self.sell_threshold:
            action = SignalAction.SELL
            reason = "ml_probability_sell"
        else:
            action = SignalAction.HOLD
            reason = "ml_probability_uncertain"
        return Signal(
            latest.symbol, action, Decimal(str(probability)), reason, latest.timestamp
        )
