"""Historical strategy simulation and performance analytics."""

from zero_trader.backtesting.engine import BacktestEngine, BacktestResult
from zero_trader.backtesting.models import BacktestConfig, BacktestFill, EquityPoint, TradeRecord
from zero_trader.backtesting.costs import ExecutionCostModel
from zero_trader.backtesting.optimizer import OptimizationResult, StrategyOptimizer
from zero_trader.backtesting.comparison import (
    StrategyComparisonResult, StrategyComparisonRow, compare_strategies,
    format_comparison_report,
)

__all__ = [
    "BacktestConfig",
    "BacktestEngine",
    "BacktestFill",
    "BacktestResult",
    "EquityPoint",
    "ExecutionCostModel",
    "OptimizationResult",
    "StrategyOptimizer",
    "StrategyComparisonResult",
    "StrategyComparisonRow",
    "compare_strategies",
    "format_comparison_report",
    "TradeRecord",
]
