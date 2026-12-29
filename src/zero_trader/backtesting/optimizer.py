"""Deterministic grid search for strategy parameters on a fixed training window.

This module ranks configurations only; callers must reserve a later, untouched
out-of-sample period for final evaluation. It does not execute live orders.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from itertools import product
from typing import Any

from zero_trader.backtesting.engine import BacktestEngine, BacktestResult
from zero_trader.backtesting.models import BacktestConfig
from zero_trader.domain import MarketBar
from zero_trader.strategies.base import Strategy


@dataclass(frozen=True, slots=True)
class OptimizationResult:
    parameters: Mapping[str, Any]
    net_return: Decimal
    max_drawdown: Decimal
    total_trades: int
    score: Decimal


class StrategyOptimizer:
    """Evaluate a bounded parameter grid and return deterministic rankings."""

    def __init__(
        self,
        backtest_config: BacktestConfig | None = None,
        drawdown_penalty: Decimal = Decimal("1"),
        minimum_trades: int = 1,
    ) -> None:
        if drawdown_penalty < 0:
            raise ValueError("drawdown_penalty must not be negative")
        if minimum_trades < 0:
            raise ValueError("minimum_trades must not be negative")
        self.engine = BacktestEngine(backtest_config)
        self.drawdown_penalty = drawdown_penalty
        self.minimum_trades = minimum_trades

    def optimize(
        self,
        bars: Sequence[MarketBar],
        parameter_grid: Mapping[str, Iterable[Any]],
        strategy_factory: Callable[[Mapping[str, Any]], Strategy],
    ) -> tuple[OptimizationResult, ...]:
        """Rank every parameter combination by return minus drawdown penalty."""
        if len(bars) < 3:
            raise ValueError("at least 3 bars are required")
        if not parameter_grid:
            raise ValueError("parameter_grid must not be empty")
        names = tuple(parameter_grid)
        values = [tuple(parameter_grid[name]) for name in names]
        if any(not options for options in values):
            raise ValueError("every parameter must have at least one candidate value")

        results: list[OptimizationResult] = []
        for combination in product(*values):
            parameters = dict(zip(names, combination, strict=True))
            strategy = strategy_factory(parameters)
            backtest: BacktestResult = self.engine.run(bars, strategy)
            if backtest.total_trades < self.minimum_trades:
                continue
            score = backtest.net_return - self.drawdown_penalty * backtest.max_drawdown
            results.append(OptimizationResult(
                parameters=parameters,
                net_return=backtest.net_return,
                max_drawdown=backtest.max_drawdown,
                total_trades=backtest.total_trades,
                score=score,
            ))
        return tuple(sorted(results, key=lambda item: item.score, reverse=True))
