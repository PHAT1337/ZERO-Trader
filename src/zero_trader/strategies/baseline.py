"""A deliberately simple moving-average baseline for pipeline testing."""

from collections.abc import Sequence
from decimal import Decimal

from zero_trader.domain import MarketBar, Signal, SignalAction, utc_now


class MovingAverageBaseline:
    def __init__(self, fast_window: int = 5, slow_window: int = 20) -> None:
        if fast_window < 2 or slow_window <= fast_window:
            raise ValueError("require 2 <= fast_window < slow_window")
        self.fast_window = fast_window
        self.slow_window = slow_window

    def generate_signal(self, history: Sequence[MarketBar]) -> Signal:
        if not history:
            raise ValueError("history must not be empty")
        latest = history[-1]
        if len(history) < self.slow_window:
            return Signal(latest.symbol, SignalAction.HOLD, Decimal("0"), "insufficient_history", utc_now())
        fast = sum((bar.close for bar in history[-self.fast_window:]), Decimal("0")) / self.fast_window
        slow = sum((bar.close for bar in history[-self.slow_window:]), Decimal("0")) / self.slow_window
        action = SignalAction.BUY if fast > slow else SignalAction.SELL if fast < slow else SignalAction.HOLD
        return Signal(latest.symbol, action, Decimal("0.5"), "moving_average_baseline", utc_now())
