"""Backtesting configuration and result models."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from zero_trader.domain import Side


@dataclass(frozen=True, slots=True)
class BacktestConfig:
    initial_cash: Decimal = Decimal("1000")
    allocation_fraction: Decimal = Decimal("0.25")
    fee_rate: Decimal = Decimal("0.001")
    spread_bps: Decimal = Decimal("5")
    slippage_bps: Decimal = Decimal("5")
    quote_currency: str = "USDT"

    def __post_init__(self) -> None:
        if self.initial_cash <= 0:
            raise ValueError("initial_cash must be positive")
        if not Decimal("0") < self.allocation_fraction <= Decimal("1"):
            raise ValueError("allocation_fraction must be in (0, 1]")
        if not Decimal("0") <= self.fee_rate < Decimal("1"):
            raise ValueError("fee_rate must be in [0, 1)")
        if not Decimal("0") <= self.spread_bps < Decimal("10000"):
            raise ValueError("spread_bps must be in [0, 10000)")
        if not Decimal("0") <= self.slippage_bps < Decimal("10000"):
            raise ValueError("slippage_bps must be in [0, 10000)")
        if not self.quote_currency.strip():
            raise ValueError("quote_currency must not be empty")


@dataclass(frozen=True, slots=True)
class BacktestFill:
    timestamp: datetime
    symbol: str
    side: Side
    quantity: Decimal
    reference_price: Decimal
    execution_price: Decimal
    notional: Decimal
    fee: Decimal


@dataclass(frozen=True, slots=True)
class TradeRecord:
    symbol: str
    entry_time: datetime
    exit_time: datetime
    quantity: Decimal
    entry_price: Decimal
    exit_price: Decimal
    entry_fee: Decimal
    exit_fee: Decimal
    net_pnl: Decimal


@dataclass(frozen=True, slots=True)
class EquityPoint:
    timestamp: datetime
    cash: Decimal
    position_quantity: Decimal
    mark_price: Decimal
    equity: Decimal
