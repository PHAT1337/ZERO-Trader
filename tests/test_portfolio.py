from decimal import Decimal

import pytest

from zero_trader.domain import Side
from zero_trader.portfolio import PortfolioManager


def test_risk_sizing_respects_trade_and_exposure_limits() -> None:
    portfolio = PortfolioManager(initial_cash=Decimal("1000"))
    quantity = portfolio.position_size("BTCUSDT", Decimal("100"), Decimal("95"))
    assert quantity == Decimal("2")
    portfolio.apply_fill("BTCUSDT", Side.BUY, quantity, Decimal("100"))
    assert portfolio.snapshot().market_value == Decimal("200")
    assert portfolio.position_size("ETHUSDT", Decimal("100"), Decimal("95")) == Decimal("2")


def test_sell_updates_realized_and_unrealized_pnl() -> None:
    portfolio = PortfolioManager()
    portfolio.apply_fill("BTCUSDT", Side.BUY, Decimal("1"), Decimal("100"))
    portfolio.mark("BTCUSDT", Decimal("110"))
    assert portfolio.snapshot().unrealized_pnl == Decimal("10")
    portfolio.apply_fill("BTCUSDT", Side.SELL, Decimal("0.5"), Decimal("120"))
    assert portfolio.snapshot().realized_pnl == Decimal("10")
    assert portfolio.positions[0].quantity == Decimal("0.5")


def test_daily_loss_limit_blocks_new_positions() -> None:
    portfolio = PortfolioManager(max_daily_loss_fraction=Decimal("0.03"))
    portfolio.apply_fill("BTCUSDT", Side.BUY, Decimal("1"), Decimal("100"))
    portfolio.apply_fill("BTCUSDT", Side.SELL, Decimal("1"), Decimal("60"))
    assert portfolio.position_size("ETHUSDT", Decimal("100"), Decimal("95")) == 0


def test_rejects_oversell_and_invalid_stop() -> None:
    portfolio = PortfolioManager()
    with pytest.raises(ValueError, match="stop_price"):
        portfolio.position_size("BTCUSDT", Decimal("100"), Decimal("100"))
    with pytest.raises(ValueError, match="held position"):
        portfolio.apply_fill("BTCUSDT", Side.SELL, Decimal("1"), Decimal("100"))
