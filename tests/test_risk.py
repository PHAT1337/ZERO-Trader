from decimal import Decimal

from zero_trader.domain import OrderRequest, Side
from zero_trader.risk import RiskLimits, RiskManager, RiskState


def test_approves_order_within_limits() -> None:
    manager = RiskManager(RiskLimits())
    order = OrderRequest("DEMO", Side.BUY, Decimal("1"), Decimal("100"))
    assert manager.evaluate(order).approved


def test_rejects_order_over_notional_limit() -> None:
    manager = RiskManager(RiskLimits(max_order_notional=Decimal("50")))
    order = OrderRequest("DEMO", Side.BUY, Decimal("1"), Decimal("100"))
    decision = manager.evaluate(order)
    assert not decision.approved
    assert decision.reason == "order_notional_limit_exceeded"


def test_rejects_when_daily_loss_limit_reached() -> None:
    state = RiskState(realized_daily_pnl=Decimal("-100"))
    manager = RiskManager(RiskLimits(max_daily_loss=Decimal("100")), state)
    order = OrderRequest("DEMO", Side.BUY, Decimal("1"), Decimal("10"))
    assert manager.evaluate(order).reason == "daily_loss_limit_reached"
