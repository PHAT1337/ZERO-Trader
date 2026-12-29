from decimal import Decimal

from zero_trader.brokers.paper import PaperBroker
from zero_trader.domain import OrderRequest, Side


def test_paper_broker_records_fill_and_fee() -> None:
    broker = PaperBroker(fee_rate=Decimal("0.01"))
    order = OrderRequest("DEMO", Side.BUY, Decimal("2"), Decimal("50"))
    fill = broker.execute(order)
    assert fill.price == Decimal("50")
    assert fill.fee == Decimal("1.00")
    assert broker.fills == [fill]
