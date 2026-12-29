# ZERO Trader — capital-aware strategy and risk design

## Objective

Primary product objective: research whether a systematic crypto strategy can eventually provide supplementary monthly income. This is an engineering objective, not a return promise. A 1,000 SEK account is too small to assume meaningful recurring income; fees, spread, minimum order sizes, and variance can dominate results.

## Initial operating profile

- Starting research equity: 1,000 SEK equivalent.
- Market: crypto spot, initially BTC/USDT and ETH/USDT.
- Execution: paper trading only.
- No leverage, borrowing, margin, or short selling.
- Timeframes: 1m for signal timing, 5m for setup confirmation, 15m for market regime.
- No live API keys in the initial system.

## Strategy research

Implement and compare strategies as independent modules rather than blending them prematurely:

1. Trend/momentum: participate only when higher-timeframe trend and lower-timeframe momentum agree.
2. Mean reversion: test only in detected range-bound regimes; disable during strong directional moves.
3. Volatility filter: avoid entries when spread/volatility makes expected edge smaller than estimated costs.
4. ML signal: initially a probability/ranking model, not a free-form agent. Train on past data only and evaluate with chronological walk-forward splits.

A strategy must beat a simple buy-and-hold and cash/no-trade baselines after fees and slippage, on unseen periods, before it is considered a candidate.

## Risk policy

High risk tolerance is not permission to remove controls. The system must preserve hard limits:

- Daily loss stop and global kill switch.
- Per-trade risk budget and maximum notional.
- Maximum concurrent positions and exposure caps.
- No order if data is stale, incomplete, duplicated, or outside expected ranges.
- No trading when estimated edge does not exceed fees + spread + slippage buffer.
- Every signal, risk decision, order intent, fill, fee, and rejection is logged.

During research, simulate a 1,000 SEK portfolio. Do not interpret that as a recommendation to deposit or trade 1,000 SEK live. Any live mode must be a separate, explicit future change with manual approval and independent review.

## Metrics

Report net return, maximum drawdown, profit factor, expectancy per trade, win/loss distribution, turnover, fees as a share of gross P&L, exposure, and monthly consistency. Include confidence intervals or sample-size warnings where possible. Never optimize solely for win rate.

## Promotion gates

1. Unit tests and data-quality checks pass.
2. Backtest includes fees, spread, slippage, and no look-ahead bias.
3. Walk-forward and out-of-sample results remain positive after costs across multiple market regimes.
4. Paper trading runs for a predeclared evaluation period and records every decision.
5. Results are reviewed before any live-trading implementation is considered.

## Architecture changes

- Add a portfolio/accounting module denominated in quote currency, with explicit fee accounting.
- Add a cost model for maker/taker fees, spread, and slippage.
- Add a market-regime classifier and strategy router.
- Add a portfolio-level risk gate independent of strategy signals.
- Add an experiment registry so model/strategy versions and parameter sets are reproducible.
- Add a performance report focused on net monthly results and drawdown.
- Keep broker execution paper-only until all promotion gates are met.

## Non-goals

- No guaranteed monthly income.
- No martingale, grid-doubling, loss-chasing, or automatic leverage.
- No model retraining directly from live P&L without controlled datasets and validation.
