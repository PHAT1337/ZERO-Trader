"""Historical strategy simulation and performance analytics."""

from zero_trader.backtesting.engine import BacktestEngine, BacktestResult
from zero_trader.backtesting.models import BacktestConfig, BacktestFill, EquityPoint, TradeRecord
from zero_trader.backtesting.costs import ExecutionCostModel
from zero_trader.backtesting.optimizer import OptimizationResult, StrategyOptimizer

__all__ = [
    "BacktestConfig",
    "BacktestEngine",
    "BacktestFill",
    "BacktestResult",
    "EquityPoint",
    "ExecutionCostModel",
    "OptimizationResult",
    "StrategyOptimizer",
    "TradeRecord",
]
