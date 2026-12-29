"""Readable text report for historical paper-trading results."""

from decimal import Decimal

from zero_trader.paper_trading.engine import PaperRunResult


def _sparkline(values: tuple[Decimal, ...]) -> str:
    if not values:
        return "(no snapshots)"
    glyphs = "▁▂▃▄▅▆▇█"
    low, high = min(values), max(values)
    if low == high:
        return glyphs[3] * len(values)
    span = high - low
    return "".join(glyphs[min(7, int((value - low) / span * 7))] for value in values)


def render_run_report(result: PaperRunResult, quote_currency: str = "USD") -> str:
    """Render final account metrics, equity trace, and simulated fills."""
    final = result.final_snapshot
    equities = tuple(snapshot.equity for snapshot in result.snapshots)
    lines = [
        "ZERO TRADER — HISTORICAL PAPER RUN",
        f"Equity: {final.equity:.2f} {quote_currency}",
        f"Cash: {final.cash:.2f} {quote_currency}",
        f"Realized P&L: {final.realized_pnl:.2f} {quote_currency}",
        f"Unrealized P&L: {final.unrealized_pnl:.2f} {quote_currency}",
        f"Simulated fills: {len(result.events)}",
        f"Equity trace: {_sparkline(equities)}",
        "Fills:",
    ]
    if not result.events:
        lines.append("  (none)")
    for event in result.events:
        fill = event.fill
        lines.append(
            f"  {fill.timestamp.isoformat()} {fill.side.value.upper()} "
            f"{fill.quantity} {fill.symbol} @ {fill.price} "
            f"(fee {fill.fee}) — {event.signal.reason}"
        )
    return "\\n".join(lines)
