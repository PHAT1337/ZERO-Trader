"""Causal, dependency-light technical feature engineering."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from math import sqrt

from zero_trader.domain import MarketBar


@dataclass(frozen=True, slots=True)
class FeatureSchema:
    fast_ema: int = 8
    slow_ema: int = 21
    rsi_period: int = 14
    volatility_period: int = 20
    volume_period: int = 20
    atr_period: int = 14

    def __post_init__(self) -> None:
        if min(self.fast_ema, self.rsi_period, self.volatility_period,
               self.volume_period, self.atr_period) < 2:
            raise ValueError("feature periods must be at least 2")
        if self.slow_ema <= self.fast_ema:
            raise ValueError("slow_ema must be greater than fast_ema")


@dataclass(frozen=True, slots=True)
class FeatureRow:
    symbol: str
    timestamp: datetime
    values: tuple[float, ...]
    names: tuple[str, ...]


def _ema(values: Sequence[float], period: int) -> list[float]:
    alpha = 2.0 / (period + 1.0)
    output: list[float] = []
    current = values[0]
    for value in values:
        current = alpha * value + (1.0 - alpha) * current
        output.append(current)
    return output


def build_feature_rows(
    bars: Sequence[MarketBar], schema: FeatureSchema | None = None
) -> list[FeatureRow]:
    """Build features at each bar using that bar and prior bars only."""
    settings = schema or FeatureSchema()
    if not bars:
        return []
    symbol = bars[0].symbol
    previous = None
    for bar in bars:
        if bar.symbol != symbol:
            raise ValueError("feature input must contain exactly one symbol")
        if previous is not None and bar.timestamp <= previous:
            raise ValueError("feature input must be strictly chronological")
        previous = bar.timestamp

    closes = [float(bar.close) for bar in bars]
    if any(value <= 0 for value in closes):
        raise ValueError("close prices must be positive")
    highs = [float(bar.high) for bar in bars]
    lows = [float(bar.low) for bar in bars]
    volumes = [float(bar.volume) for bar in bars]
    fast = _ema(closes, settings.fast_ema)
    slow = _ema(closes, settings.slow_ema)
    returns = [0.0] + [
        closes[i] / closes[i - 1] - 1.0 if closes[i - 1] else 0.0
        for i in range(1, len(closes))
    ]
    rows: list[FeatureRow] = []
    names = (
        "return_1", "ema_gap", "rsi", "realized_volatility",
        "atr_fraction", "volume_ratio",
    )

    for i, bar in enumerate(bars):
        start = max(1, i - settings.rsi_period + 1)
        changes = [closes[j] - closes[j - 1] for j in range(start, i + 1)]
        gains = [max(change, 0.0) for change in changes]
        losses = [max(-change, 0.0) for change in changes]
        avg_gain = sum(gains) / len(gains) if gains else 0.0
        avg_loss = sum(losses) / len(losses) if losses else 0.0
        rsi = 50.0 if avg_gain == avg_loss == 0 else (
            100.0 if avg_loss == 0 else 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)
        )

        vol_start = max(0, i - settings.volatility_period + 1)
        window_returns = returns[vol_start:i + 1]
        mean_return = sum(window_returns) / len(window_returns)
        volatility = sqrt(sum((x - mean_return) ** 2 for x in window_returns) / len(window_returns))

        tr_start = max(0, i - settings.atr_period + 1)
        true_ranges = []
        for j in range(tr_start, i + 1):
            prior_close = closes[j - 1] if j else closes[j]
            true_ranges.append(max(
                highs[j] - lows[j],
                abs(highs[j] - prior_close),
                abs(lows[j] - prior_close),
            ))
        atr_fraction = (sum(true_ranges) / len(true_ranges)) / closes[i] if closes[i] else 0.0

        volume_start = max(0, i - settings.volume_period + 1)
        average_volume = sum(volumes[volume_start:i + 1]) / (i - volume_start + 1)
        volume_ratio = volumes[i] / average_volume if average_volume else 0.0
        ema_gap = (fast[i] - slow[i]) / closes[i] if closes[i] else 0.0

        values = (returns[i], ema_gap, rsi / 100.0, volatility, atr_fraction, volume_ratio)
        rows.append(FeatureRow(bar.symbol, bar.timestamp, values, names))
    return rows
