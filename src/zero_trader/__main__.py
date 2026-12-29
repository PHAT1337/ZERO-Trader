"""Command-line entry point."""

from decimal import Decimal

from zero_trader.brokers.paper import PaperBroker
from zero_trader.domain import OrderRequest, Side
from zero_trader.risk import RiskLimits, RiskManager


def main() -> None:
    order = OrderRequest("DEMO", Side.BUY, Decimal("1"), Decimal("100"))
    risk = RiskManager(RiskLimits())
    decision = risk.evaluate(order)
    print(f"Mode: PAPER ONLY | Risk: {decision.reason}")
    if decision.approved:
        fill = PaperBroker().execute(order)
        print(f"Simulated fill: {fill.side} {fill.quantity} {fill.symbol} @ {fill.price}; fee={fill.fee}")


if __name__ == "__main__":
    main()
