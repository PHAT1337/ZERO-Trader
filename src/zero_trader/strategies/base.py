"""Strategy protocol."""

from typing import Protocol, Sequence

from zero_trader.domain import MarketBar, Signal


class Strategy(Protocol):
    def generate_signal(self, history: Sequence[MarketBar]) -> Signal:
        """Generate a signal from chronological market history."""
