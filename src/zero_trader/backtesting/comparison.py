"""Fair, same-data comparison of independent strategy implementations."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from zero_trader.backtesting.engine import BacktestEngine, BacktestResult
from zero_trader.backtesting.models import BacktestConfig
from zero_trader.domain import MarketBar
from zero_trader.strategies.base import Strategy


@dataclass(frozen=True, slots=True)
class StrategyComparisonRow:
    name: str
    result: BacktestResult


@dataclass(frozen=True, slots=True)
class StrategyComparisonResult:
    rows: tuple[StrategyComparisonRow, ...]
    quote_currency: str

    @property
    def best_by_net_return(self) -> StrategyComparisonRow | None:
        return self.rows[0] if self.rows else None


def compare_strategies(
    bars: Sequence[MarketBar],
    strategy_factories: Mapping[str, Callable[[], Strategy]],
    config: BacktestConfig | None = None,
    warmup_bars: Sequence[MarketBar] = (),
) -> StrategyComparisonResult:
    """Run fresh strategies on identical bars and identical execution assumptions.

    Factories are called once per strategy so mutable strategy state cannot leak
    between runs. Results are ranked by net return, with drawdown as tie-breaker.
    This is a comparison harness, not a train/test split: callers must ensure
    model fitting uses only data available before the evaluation window. Optional
    warmup bars prime feature history but are excluded from simulated trading.
    """
    if not bars:
        raise ValueError("bars must not be empty")
    if not strategy_factories:
        raise ValueError("at least one strategy factory is required")
    if any(not name.strip() for name in strategy_factories):
        raise ValueError("strategy names must not be empty")
    settings = config or BacktestConfig()
    rows: list[StrategyComparisonRow] = []
    for name, factory in strategy_factories.items():
        strategy = factory()
        result = BacktestEngine(settings).run(bars, strategy, warmup_bars=warmup_bars)
        rows.append(StrategyComparisonRow(name, result))
    rows.sort(key=lambda row: (row.result.net_return, -row.result.max_drawdown), reverse=True)
    return StrategyComparisonResult(tuple(rows), settings.quote_currency)


def format_comparison_report(result: StrategyComparisonResult) -> str:
    """Format comparable performance metrics using the shared quote currency."""
    lines = [
        "ZERO TRADER — STRATEGY COMPARISON",
        f"Currency: {result.quote_currency}",
        "Strategy | Return | Net P&L | Max DD | Trades | Win rate | Fees",
        "---------|--------|---------|--------|--------|----------|-----",
    ]
    for row in result.rows:
        metrics = row.result
        lines.append(
            f"{row.name} | {metrics.net_return:.2%} | "
            f"{metrics.net_pnl:.2f} | {metrics.max_drawdown:.2%} | "
            f"{metrics.total_trades} | {metrics.win_rate:.2%} | "
            f"{metrics.total_fees:.2f}"
        )
    if not result.rows:
        lines.append("(no strategies)")
    lines.append("All rows use the same bars, capital, allocation, fees, spread, and slippage.")
    return "\n".join(lines)
