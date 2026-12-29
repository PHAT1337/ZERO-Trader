"""Single-symbol, long-only event-driven backtesting engine.

Signals are calculated using bars strictly earlier than the execution bar. Orders
are filled at the next bar's open with configurable spread, slippage, and fees.
This deliberately avoids filling at the same close that generated a signal.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from zero_trader.backtesting.costs import ExecutionCostModel
from zero_trader.backtesting.models import (
    BacktestConfig,
    BacktestFill,
    EquityPoint,
    TradeRecord,
)
from zero_trader.domain import MarketBar, Side, SignalAction
from zero_trader.strategies.base import Strategy


@dataclass(frozen=True, slots=True)
class BacktestResult:
    symbol: str
    initial_cash: Decimal
    final_equity: Decimal
    net_pnl: Decimal
    net_return: Decimal
    max_drawdown: Decimal
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: Decimal
    profit_factor: Decimal | None
    total_fees: Decimal
    fills: tuple[BacktestFill, ...]
    trades: tuple[TradeRecord, ...]
    equity_curve: tuple[EquityPoint, ...]


class BacktestEngine:
    """Run one strategy against chronological bars for one symbol."""

    def __init__(self, config: BacktestConfig | None = None) -> None:
        self.config = config or BacktestConfig()
        self.costs = ExecutionCostModel(
            fee_rate=self.config.fee_rate,
            spread_bps=self.config.spread_bps,
            slippage_bps=self.config.slippage_bps,
        )

    def run(
        self,
        bars: Sequence[MarketBar],
        strategy: Strategy,
        warmup_bars: Sequence[MarketBar] = (),
    ) -> BacktestResult:
        """Backtest evaluation bars, optionally priming strategy history without trading.

        Warmup bars must immediately precede evaluation bars. They are visible to
        strategy feature calculations but never generate fills or equity points.
        """
        if not bars:
            raise ValueError("backtest bars must not be empty")
        symbol = bars[0].symbol
        previous_timestamp = None
        for bar in (*warmup_bars, *bars):
            if bar.symbol != symbol:
                raise ValueError("backtest bars must contain exactly one symbol")
            if previous_timestamp is not None and bar.timestamp <= previous_timestamp:
                raise ValueError("bars must be strictly chronological without duplicates")
            previous_timestamp = bar.timestamp

        cash = self.config.initial_cash
        quantity = Decimal("0")
        fills: list[BacktestFill] = []
        trades: list[TradeRecord] = []
        equity_curve: list[EquityPoint] = []
        entry_time = None
        entry_price = Decimal("0")
        entry_fee = Decimal("0")
        entry_quantity = Decimal("0")
        total_fees = Decimal("0")

        first = bars[0]
        equity_curve.append(EquityPoint(first.timestamp, cash, quantity, first.close, cash))

        for index in range(1, len(bars)):
            execution_bar = bars[index]
            history = (*warmup_bars, *bars[:index])
            signal = strategy.generate_signal(history)
            if signal.symbol != symbol:
                raise ValueError("strategy returned a signal for a different symbol")

            if signal.action == SignalAction.BUY and quantity == 0:
                reference = execution_bar.open
                price = self.costs.execution_price(reference, Side.BUY)
                target_notional = cash * self.config.allocation_fraction
                buy_quantity = target_notional / (price * (Decimal("1") + self.costs.fee_rate))
                notional = buy_quantity * price
                fee = self.costs.fee(notional)
                total_cost = notional + fee
                if buy_quantity > 0 and total_cost <= cash:
                    cash -= total_cost
                    quantity = buy_quantity
                    entry_time = execution_bar.timestamp
                    entry_price = price
                    entry_fee = fee
                    entry_quantity = buy_quantity
                    total_fees += fee
                    fills.append(BacktestFill(
                        execution_bar.timestamp, symbol, Side.BUY, buy_quantity,
                        reference, price, notional, fee
                    ))

            elif signal.action == SignalAction.SELL and quantity > 0:
                reference = execution_bar.open
                price = self.costs.execution_price(reference, Side.SELL)
                notional = quantity * price
                fee = self.costs.fee(notional)
                cash += notional - fee
                total_fees += fee
                fills.append(BacktestFill(
                    execution_bar.timestamp, symbol, Side.SELL, quantity,
                    reference, price, notional, fee
                ))
                if entry_time is not None:
                    net_pnl = (price - entry_price) * entry_quantity - entry_fee - fee
                    trades.append(TradeRecord(
                        symbol, entry_time, execution_bar.timestamp, entry_quantity,
                        entry_price, price, entry_fee, fee, net_pnl
                    ))
                quantity = Decimal("0")
                entry_time = None
                entry_price = Decimal("0")
                entry_fee = Decimal("0")
                entry_quantity = Decimal("0")

            equity = cash + quantity * execution_bar.close
            equity_curve.append(
                EquityPoint(execution_bar.timestamp, cash, quantity, execution_bar.close, equity)
            )

        # Mark open inventory to the final close; do not force a synthetic liquidation.
        final_equity = equity_curve[-1].equity
        peak = self.config.initial_cash
        max_drawdown = Decimal("0")
        for point in equity_curve:
            peak = max(peak, point.equity)
            if peak > 0:
                drawdown = (peak - point.equity) / peak
                max_drawdown = max(max_drawdown, drawdown)

        wins = sum(1 for trade in trades if trade.net_pnl > 0)
        losses = sum(1 for trade in trades if trade.net_pnl < 0)
        gross_profit = sum((t.net_pnl for t in trades if t.net_pnl > 0), Decimal("0"))
        gross_loss = abs(sum((t.net_pnl for t in trades if t.net_pnl < 0), Decimal("0")))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else (
            None if gross_profit == 0 else Decimal("Infinity")
        )
        net_pnl = final_equity - self.config.initial_cash
        net_return = net_pnl / self.config.initial_cash

        return BacktestResult(
            symbol=symbol,
            initial_cash=self.config.initial_cash,
            final_equity=final_equity,
            net_pnl=net_pnl,
            net_return=net_return,
            max_drawdown=max_drawdown,
            total_trades=len(trades),
            winning_trades=wins,
            losing_trades=losses,
            win_rate=Decimal(wins) / Decimal(len(trades)) if trades else Decimal("0"),
            profit_factor=profit_factor,
            total_fees=total_fees,
            fills=tuple(fills),
            trades=tuple(trades),
            equity_curve=tuple(equity_curve),
        )
