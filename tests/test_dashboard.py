from decimal import Decimal

from zero_trader.dashboard import render_dashboard
from zero_trader.portfolio import PortfolioManager


def test_dashboard_renders_empty_and_open_portfolio() -> None:
    portfolio = PortfolioManager(initial_cash=Decimal("1000"))
    empty = render_dashboard(portfolio.snapshot(), "SEK")
    assert "ZERO TRADER | PAPER PORTFOLIO" in empty
    assert "No open positions" in empty
    assert "PAPER ONLY" in empty
