"""Paper-trading simulation engine."""

from zero_trader.paper_trading.journal import read_run_journal, write_run_journal
from zero_trader.paper_trading.report import render_run_report
from zero_trader.paper_trading.engine import (
    PaperRunResult,
    PaperTradeEvent,
    PaperTradingEngine,
)

__all__ = ["PaperRunResult", "PaperTradeEvent", "PaperTradingEngine", "read_run_journal", "write_run_journal", "render_run_report"]
