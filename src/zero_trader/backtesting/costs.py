"""Transparent spread, slippage, and fee model."""

from decimal import Decimal

from zero_trader.domain import Side


class ExecutionCostModel:
    def __init__(
        self,
        fee_rate: Decimal = Decimal("0.001"),
        spread_bps: Decimal = Decimal("5"),
        slippage_bps: Decimal = Decimal("5"),
    ) -> None:
        if not Decimal("0") <= fee_rate < Decimal("1"):
            raise ValueError("fee_rate must be in [0, 1)")
        if not Decimal("0") <= spread_bps < Decimal("10000"):
            raise ValueError("spread_bps must be in [0, 10000)")
        if not Decimal("0") <= slippage_bps < Decimal("10000"):
            raise ValueError("slippage_bps must be in [0, 10000)")
        self.fee_rate = fee_rate
        self.half_spread_rate = spread_bps / Decimal("20000")
        self.slippage_rate = slippage_bps / Decimal("10000")

    def execution_price(self, reference_price: Decimal, side: Side) -> Decimal:
        if reference_price <= 0:
            raise ValueError("reference_price must be positive")
        adjustment = self.half_spread_rate + self.slippage_rate
        multiplier = Decimal("1") + adjustment if side == Side.BUY else Decimal("1") - adjustment
        return reference_price * multiplier

    def fee(self, notional: Decimal) -> Decimal:
        if notional < 0:
            raise ValueError("notional must not be negative")
        return notional * self.fee_rate
