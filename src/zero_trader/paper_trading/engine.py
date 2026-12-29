"""Deterministic historical paper-trading loop; never connects to live venues."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from zero_trader.brokers.paper import PaperBroker
from zero_trader.domain import Fill, MarketBar, OrderRequest, Side, Signal, SignalAction
from zero_trader.portfolio import PortfolioManager, PortfolioSnapshot
from zero_trader.strategies.base import Strategy


@dataclass(frozen=True, slots=True)
class PaperTradeEvent:
    signal: Signal
    fill: Fill


@dataclass(frozen=True, slots=True)
class PaperRunResult:
    snapshots: tuple[PortfolioSnapshot, ...]
    events: tuple[PaperTradeEvent, ...]
    final_snapshot: PortfolioSnapshot


class PaperTradingEngine:
    """Run a strategy on historical bars with next-bar-open simulated fills."""

    def __init__(
        self,
        portfolio: PortfolioManager | None = None,
        broker: PaperBroker | None = None,
        stop_distance_fraction: Decimal = Decimal("0.02"),
    ) -> None:
        if not Decimal("0") < stop_distance_fraction < Decimal("1"):
            raise ValueError("stop_distance_fraction must be in (0, 1)")
        self.portfolio = portfolio or PortfolioManager()
        self.broker = broker or PaperBroker()
        self.stop_distance_fraction = stop_distance_fraction

    def run(self, bars: Sequence[MarketBar], strategy: Strategy) -> PaperRunResult:
        if len(bars) < 2:
            raise ValueError("at least 2 bars are required")
        symbol = bars[0].symbol
        previous = None
        for bar in bars:
            if bar.symbol != symbol:
                raise ValueError("paper run must contain exactly one symbol")
            if previous is not None and bar.timestamp <= previous:
                raise ValueError("bars must be strictly chronological")
            previous = bar.timestamp

        history: list[MarketBar] = []
        snapshots: list[PortfolioSnapshot] = []
        events: list[PaperTradeEvent] = []
        for index, bar in enumerate(bars):
            history.append(bar)
            self.portfolio.mark(symbol, bar.close)
            if index == len(bars) - 1:
                snapshots.append(self.portfolio.snapshot())
                break

            signal = strategy.generate_signal(tuple(history))
            if signal.symbol != symbol:
                raise ValueError("strategy returned a signal for a different symbol")
            if signal.timestamp > bar.timestamp:
                raise ValueError("strategy signal timestamp cannot be in the future")
            execution_bar = bars[index + 1]
            price = execution_bar.open

            if signal.action == SignalAction.BUY and symbol not in {
                position.symbol for position in self.portfolio.positions
            }:
                stop = price * (Decimal("1") - self.stop_distance_fraction)
                quantity = self.portfolio.position_size(symbol, price, stop)
                if quantity > 0:
                    order = OrderRequest(symbol, Side.BUY, quantity, price)
                    fill = self.broker.execute(order, timestamp=execution_bar.timestamp)
                    self.portfolio.apply_fill(fill.symbol, fill.side, fill.quantity, fill.price, fill.fee)
                    events.append(PaperTradeEvent(signal, fill))
            elif signal.action == SignalAction.SELL:
                position = next(
                    (item for item in self.portfolio.positions if item.symbol == symbol), None
                )
                if position is not None:
                    order = OrderRequest(symbol, Side.SELL, position.quantity, price)
                    fill = self.broker.execute(order)
                    self.portfolio.apply_fill(fill.symbol, fill.side, fill.quantity, fill.price, fill.fee)
                    events.append(PaperTradeEvent(signal, fill))

            self.portfolio.mark(symbol, execution_bar.open)
            snapshots.append(self.portfolio.snapshot())

        return PaperRunResult(tuple(snapshots), tuple(events), self.portfolio.snapshot())
