from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from zero_trader.domain import MarketBar, Signal, SignalAction
from zero_trader.paper_trading import PaperTradingEngine
from zero_trader.portfolio import PortfolioManager


def bars(prices: list[str]) -> list[MarketBar]:
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return [
        MarketBar(
            "BTCUSDT", start + timedelta(minutes=i), Decimal(price),
            Decimal(price) + 1, Decimal(price) - 1, Decimal(price), Decimal("10"),
        )
        for i, price in enumerate(prices)
    ]


class SequenceStrategy:
    def __init__(self, actions: list[SignalAction]) -> None:
        self.actions = actions
        self.index = 0

    def generate_signal(self, history):
        action = self.actions[self.index]
        self.index += 1
        return Signal(history[-1].symbol, action, Decimal("1"), "test", history[-1].timestamp)


def test_paper_engine_buys_and_sells_at_next_bar_open() -> None:
    strategy = SequenceStrategy([SignalAction.BUY, SignalAction.SELL])
    portfolio = PortfolioManager(initial_cash=Decimal("1000"))
    engine = PaperTradingEngine(portfolio=portfolio, stop_distance_fraction=Decimal("0.10"))
    result = engine.run(bars(["100", "110", "120"]), strategy)
    assert len(result.events) == 2
    assert result.events[0].fill.price == Decimal("110")
    assert result.events[0].fill.timestamp == bars(["100", "110", "120"])[1].timestamp
    assert result.events[1].fill.price == Decimal("120")
    assert result.events[1].fill.timestamp == bars(["100", "110", "120"])[2].timestamp
    assert result.final_snapshot.positions == ()
    assert result.final_snapshot.realized_pnl > 0


def test_paper_engine_rejects_unsorted_and_multi_symbol_input() -> None:
    source = bars(["100", "101", "102"])
    with pytest.raises(ValueError, match="strictly chronological"):
        PaperTradingEngine().run([source[1], source[0]], SequenceStrategy([SignalAction.HOLD]))
    other = MarketBar(
        "ETHUSDT", source[1].timestamp, Decimal("10"), Decimal("11"),
        Decimal("9"), Decimal("10"), Decimal("1"),
    )
    with pytest.raises(ValueError, match="exactly one symbol"):
        PaperTradingEngine().run([source[0], other], SequenceStrategy([SignalAction.HOLD]))


def test_paper_engine_does_not_execute_final_bar_signal() -> None:
    strategy = SequenceStrategy([SignalAction.BUY])
    result = PaperTradingEngine().run(bars(["100", "101"]), strategy)
    assert result.events == ()
