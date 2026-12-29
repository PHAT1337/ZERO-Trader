from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from zero_trader.backtesting import BacktestConfig, BacktestEngine
from zero_trader.domain import MarketBar, Signal, SignalAction


class ScriptedStrategy:
    def __init__(self, actions: list[SignalAction]) -> None:
        self.actions = actions
        self.calls = 0

    def generate_signal(self, history):
        action = self.actions[self.calls]
        self.calls += 1
        return Signal(history[-1].symbol, action, Decimal("1"), "test", history[-1].timestamp)


def make_bars(opens: list[str], closes: list[str]) -> list[MarketBar]:
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    bars = []
    for i, (open_price, close_price) in enumerate(zip(opens, closes, strict=True)):
        bars.append(MarketBar(
            "BTCUSDT", start + timedelta(minutes=i),
            Decimal(open_price), max(Decimal(open_price), Decimal(close_price)) + 1,
            min(Decimal(open_price), Decimal(close_price)) - 1,
            Decimal(close_price), Decimal("10")
        ))
    return bars


def test_buy_signal_executes_at_next_bar_open_not_signal_close() -> None:
    bars = make_bars(["100", "110", "120"], ["105", "115", "125"])
    strategy = ScriptedStrategy([SignalAction.BUY, SignalAction.HOLD])
    config = BacktestConfig(
        initial_cash=Decimal("1000"), allocation_fraction=Decimal("1"),
        fee_rate=Decimal("0"), spread_bps=Decimal("0"), slippage_bps=Decimal("0")
    )
    result = BacktestEngine(config).run(bars, strategy)
    assert result.fills[0].reference_price == Decimal("110")
    assert result.fills[0].timestamp == bars[1].timestamp


def test_round_trip_accounts_for_fees_and_costs() -> None:
    bars = make_bars(["100", "100", "110"], ["100", "105", "110"])
    strategy = ScriptedStrategy([SignalAction.BUY, SignalAction.SELL])
    config = BacktestConfig(
        initial_cash=Decimal("1000"), allocation_fraction=Decimal("1"),
        fee_rate=Decimal("0.01"), spread_bps=Decimal("10"), slippage_bps=Decimal("10")
    )
    result = BacktestEngine(config).run(bars, strategy)
    assert len(result.fills) == 2
    assert result.total_fees > 0
    assert result.trades[0].net_pnl < Decimal("100")


def test_rejects_unsorted_or_duplicate_bars() -> None:
    bars = make_bars(["100", "101"], ["100", "101"])
    with pytest.raises(ValueError, match="strictly chronological"):
        BacktestEngine().run([bars[1], bars[0]], ScriptedStrategy([SignalAction.HOLD]))


def test_rejects_multiple_symbols() -> None:
    bars = make_bars(["100", "101"], ["100", "101"])
    second = MarketBar("ETHUSDT", bars[1].timestamp, Decimal("100"), Decimal("102"),
                       Decimal("99"), Decimal("101"), Decimal("5"))
    with pytest.raises(ValueError, match="exactly one symbol"):
        BacktestEngine().run([bars[0], second], ScriptedStrategy([SignalAction.HOLD]))


def test_no_trade_keeps_initial_equity() -> None:
    bars = make_bars(["100", "101", "102"], ["100", "101", "102"])
    strategy = ScriptedStrategy([SignalAction.HOLD, SignalAction.HOLD])
    result = BacktestEngine().run(bars, strategy)
    assert result.final_equity == Decimal("1000")
    assert result.total_trades == 0
    assert result.net_return == Decimal("0")

def test_strategy_never_sees_execution_bar() -> None:
    bars = make_bars(["100", "110"], ["105", "115"])

    class HistoryLengthStrategy:
        observed_lengths = []

        def generate_signal(self, history):
            self.observed_lengths.append(len(history))
            return Signal(history[-1].symbol, SignalAction.HOLD, Decimal("0"), "test", history[-1].timestamp)

    strategy = HistoryLengthStrategy()
    BacktestEngine().run(bars, strategy)
    assert strategy.observed_lengths == [1]


def test_config_rejects_invalid_allocation() -> None:
    with pytest.raises(ValueError, match="allocation_fraction"):
        BacktestConfig(allocation_fraction=Decimal("1.1"))


def test_open_position_is_marked_to_market_at_final_close() -> None:
    bars = make_bars(["100", "100", "120"], ["100", "100", "120"])
    strategy = ScriptedStrategy([SignalAction.BUY, SignalAction.HOLD])
    config = BacktestConfig(
        initial_cash=Decimal("1000"), allocation_fraction=Decimal("1"),
        fee_rate=Decimal("0"), spread_bps=Decimal("0"), slippage_bps=Decimal("0")
    )
    result = BacktestEngine(config).run(bars, strategy)
    assert result.total_trades == 0
    assert result.final_equity == Decimal("1200")


def test_optimizer_ranks_parameter_combinations_deterministically() -> None:
    from zero_trader.backtesting import StrategyOptimizer

    bars = make_bars(["100", "100", "100", "100"], ["100", "100", "100", "100"])

    class ParamStrategy:
        def __init__(self, buy: bool):
            self.buy = buy
            self.calls = 0

        def generate_signal(self, history):
            self.calls += 1
            action = SignalAction.BUY if self.buy and self.calls == 1 else SignalAction.HOLD
            return Signal(history[-1].symbol, action, Decimal("1"), "optimizer-test",
                          history[-1].timestamp)

    optimizer = StrategyOptimizer(
        BacktestConfig(initial_cash=Decimal("1000"), fee_rate=Decimal("0"),
                       spread_bps=Decimal("0"), slippage_bps=Decimal("0")),
        minimum_trades=0,
    )
    results = optimizer.optimize(
        bars, {"buy": [False, True]}, lambda params: ParamStrategy(params["buy"])
    )
    assert len(results) == 2
    assert results[0].score >= results[1].score


def test_optimizer_rejects_empty_parameter_candidates() -> None:
    from zero_trader.backtesting import StrategyOptimizer

    bars = make_bars(["100", "100", "100"], ["100", "100", "100"])
    with pytest.raises(ValueError, match="at least one candidate"):
        StrategyOptimizer().optimize(bars, {"fast": []}, lambda params: ScriptedStrategy([]))
