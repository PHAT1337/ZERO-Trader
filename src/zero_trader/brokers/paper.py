"""Deterministic paper broker. Never routes orders to an exchange."""

from decimal import Decimal

from zero_trader.domain import Fill, OrderRequest, utc_now


class PaperBroker:
    def __init__(self, fee_rate: Decimal = Decimal("0.001")) -> None:
        if not Decimal("0") <= fee_rate < Decimal("1"):
            raise ValueError("fee_rate must be in [0, 1)")
        self.fee_rate = fee_rate
        self.fills: list[Fill] = []

    def execute(self, order: OrderRequest) -> Fill:
        fee = order.quantity * order.reference_price * self.fee_rate
        fill = Fill(
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            price=order.reference_price,
            fee=fee,
            timestamp=utc_now(),
        )
        self.fills.append(fill)
        return fill
