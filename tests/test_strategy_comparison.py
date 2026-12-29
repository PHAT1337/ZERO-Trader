from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from zero_trader.backtesting import (
    BacktestConfig, compare_strategies,
    format_comparison_report,
)
from zero_trader.domain import Signal, SignalAction
from zero_trader.domain import MarketBar


def make_bars(opens: list[str], closes: list[str]) -> list[MarketBar]:
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return [MarketBar("BTCUSDT", start + timedelta(minutes=i), Decimal(open_price),
                      max(Decimal(open_price), Decimal(close_price)) + 1,
                      min(Decimal(open_price), Decimal(close_price)) - 1,
                      Decimal(close_price), Decimal("10"))
            for i, (open_price, close_price) in enumerate(zip(opens, closes, strict=True))]


class FixedActionStrategy:
    def __init__(self, action: SignalAction) -> None:
        self.action = action

    def generate_signal(self, history):
        return Signal(history[-1].symbol, self.action, Decimal("1"),
                      self.action.value, history[-1].timestamp)


def test_comparison_runs_all_strategies_with_shared_cost_config() -> None:
    bars = make_bars(["100", "100", "110", "110"], ["100", "105", "110", "115"])
    config = BacktestConfig(
        initial_cash=Decimal("1000"), allocation_fraction=Decimal("1"),
        fee_rate=Decimal("0.01"), spread_bps=Decimal("10"), slippage_bps=Decimal("10"),
    )
    result = compare_strategies(
        bars,
        {"buy_hold": lambda: FixedActionStrategy(SignalAction.BUY),
         "stay_flat": lambda: FixedActionStrategy(SignalAction.HOLD)},
        config,
    )
    assert len(result.rows) == 2
    assert all(row.result.total_fees > 0 for row in result.rows if row.result.fills)
    assert result.best_by_net_return is not None
    assert "same bars" in format_comparison_report(result)


def test_comparison_requires_data_and_strategy() -> None:
    with pytest.raises(ValueError, match="bars must not be empty"):
        compare_strategies([], {"flat": lambda: FixedActionStrategy(SignalAction.HOLD)})
    with pytest.raises(ValueError, match="at least one strategy"):
        compare_strategies(make_bars(["100"], ["100"]), {})
