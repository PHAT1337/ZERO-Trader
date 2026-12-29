# ZERO Trader

An experimental, modular algorithmic trading research platform.

> Safety-first: the initial release is paper-trading only. It does not connect to a live brokerage or place real orders.

## Goals
- Collect and normalize market data (provider adapters added separately).
- Generate explainable trading signals.
- Enforce risk limits before every simulated order.
- Execute and record paper trades.
- Backtest strategies with realistic fees and slippage.
- Evaluate models out-of-sample before considering any live integration.

## Architecture
- `domain`: typed market, signal, order, and portfolio models.
- `risk`: pre-trade and daily risk controls.
- `brokers`: paper broker implementation.
- `strategies`: strategy protocol and baseline example.
- `engine`: orchestration.
- `tests`: deterministic unit tests.

## Quick start
Requires Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
source .venv/bin/activate
pip install -e ".[dev]"
pytest
python -m zero_trader
```

## Current safety defaults
- Paper execution only.
- No exchange credentials required.
- Reject orders without a valid price, quantity, or risk approval.
- No leverage or short selling in the initial paper broker.

## Roadmap
1. Core domain, paper broker, risk controls, and tests.
2. Historical market-data ingestion and backtesting.
3. Baseline strategies and performance reporting.
4. ML feature pipeline and walk-forward evaluation.
5. Optional broker adapter only after explicit design and risk review.

This project is for software engineering and research, not investment advice. Trading can result in losses.
