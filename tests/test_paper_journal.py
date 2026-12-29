from datetime import datetime, timedelta, timezone
from decimal import Decimal

from zero_trader.domain import MarketBar, Signal, SignalAction
from zero_trader.paper_trading import (
    PaperRunResult, PaperTradeEvent, PaperTradingEngine,
    read_run_journal, render_run_report, write_run_journal,
)


class BuyOnce:
    def generate_signal(self, history):
        return Signal(history[-1].symbol, SignalAction.BUY, Decimal("1"), "test-entry", history[-1].timestamp)


def test_journal_round_trip_and_report(tmp_path) -> None:
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    bars = [
        MarketBar("BTCUSDT", start + timedelta(minutes=i), Decimal(price),
                  Decimal(price) + 1, Decimal(price) - 1, Decimal(price), Decimal("10"))
        for i, price in enumerate(["100", "101", "102"])
    ]
    result = PaperTradingEngine().run(bars, BuyOnce())
    path = tmp_path / "journal" / "run.jsonl"
    count = write_run_journal(path, result)
    records = read_run_journal(path)

    assert count == len(records)
    assert records[0]["type"] == "run_summary"
    assert sum(record["type"] == "trade_event" for record in records) == 1
    assert "Equity trace:" in render_run_report(result)
    assert "BUY" in render_run_report(result)


def test_empty_journal_result_has_readable_report() -> None:
    from zero_trader.portfolio import PortfolioManager

    snapshot = PortfolioManager().snapshot()
    result = PaperRunResult((snapshot,), (), snapshot)
    report = render_run_report(result)
    assert "Simulated fills: 0" in report
    assert "(none)" in report
