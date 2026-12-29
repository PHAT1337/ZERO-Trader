"""Risk checks for paper orders."""

from dataclasses import dataclass
from decimal import Decimal

from zero_trader.domain import OrderRequest


@dataclass(frozen=True, slots=True)
class RiskLimits:
    max_order_notional: Decimal = Decimal("1000")
    max_daily_loss: Decimal = Decimal("100")
    max_position_quantity: Decimal = Decimal("10")


@dataclass(slots=True)
class RiskState:
    realized_daily_pnl: Decimal = Decimal("0")


@dataclass(frozen=True, slots=True)
class RiskDecision:
    approved: bool
    reason: str


class RiskManager:
    def __init__(self, limits: RiskLimits, state: RiskState | None = None) -> None:
        self.limits = limits
        self.state = state or RiskState()

    def evaluate(self, order: OrderRequest) -> RiskDecision:
        notional = order.quantity * order.reference_price
        if notional > self.limits.max_order_notional:
            return RiskDecision(False, "order_notional_limit_exceeded")
        if order.quantity > self.limits.max_position_quantity:
            return RiskDecision(False, "position_quantity_limit_exceeded")
        if self.state.realized_daily_pnl <= -self.limits.max_daily_loss:
            return RiskDecision(False, "daily_loss_limit_reached")
        return RiskDecision(True, "approved")
