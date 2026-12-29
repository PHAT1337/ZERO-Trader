"""Dependency-free text dashboard for paper portfolio snapshots."""

from decimal import Decimal

from zero_trader.portfolio import PortfolioSnapshot


def _money(value: Decimal, currency: str) -> str:
    return f"{value:,.2f} {currency}"


def render_dashboard(snapshot: PortfolioSnapshot, quote_currency: str = "USD") -> str:
    """Render a stable, terminal-friendly overview of paper portfolio state."""
    if not quote_currency.strip():
        raise ValueError("quote_currency must not be empty")
    lines = [
        "ZERO TRADER | PAPER PORTFOLIO",
        "=" * 34,
        f"Cash:             {_money(snapshot.cash, quote_currency)}",
        f"Equity:           {_money(snapshot.equity, quote_currency)}",
        f"Open exposure:    {_money(snapshot.market_value, quote_currency)}",
        f"Realized P&L:     {_money(snapshot.realized_pnl, quote_currency)}",
        f"Unrealized P&L:   {_money(snapshot.unrealized_pnl, quote_currency)}",
        f"Daily realized:   {_money(snapshot.daily_realized_pnl, quote_currency)}",
        "",
        "OPEN POSITIONS",
        "-" * 34,
    ]
    if not snapshot.positions:
        lines.append("No open positions")
    else:
        for position in snapshot.positions:
            lines.append(
                f"{position.symbol}: {position.quantity} @ {position.average_entry} "
                f"| mark {position.mark_price} | value "
                f"{_money(position.market_value, quote_currency)} | uPnL "
                f"{_money(position.unrealized_pnl, quote_currency)}"
            )
    lines.extend(["", "Execution mode: PAPER ONLY"])
    return "\n".join(lines)
