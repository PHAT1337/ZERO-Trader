"""Small atomic JSONL cache for normalized OHLCV bars."""

import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from zero_trader.domain import MarketBar
from zero_trader.market_data.errors import CacheError, DataValidationError


class JsonlBarCache:
    """Persist bars as JSON Lines, one symbol/interval file per cache key."""

    def __init__(self, directory: str | Path) -> None:
        self.directory = Path(directory)

    @staticmethod
    def _safe_key(value: str) -> str:
        cleaned = "".join(char if char.isalnum() or char in "-_." else "_" for char in value)
        if not cleaned or cleaned in {".", ".."}:
            raise ValueError("cache key must contain safe characters")
        return cleaned

    @staticmethod
    def _range_key(start: datetime | None, end: datetime | None) -> str:
        if start is None or end is None:
            return "all"
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("cache range must be timezone-aware")
        left = start.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        right = end.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        return f"{left}_{right}"

    def _path(
        self, symbol: str, interval: str,
        start: datetime | None = None, end: datetime | None = None,
    ) -> Path:
        key = self._range_key(start, end)
        return self.directory / (
            f"{self._safe_key(symbol.upper())}_{self._safe_key(interval)}_{key}.jsonl"
        )

    def save(
        self, symbol: str, interval: str, bars: list[MarketBar],
        start: datetime | None = None, end: datetime | None = None,
    ) -> Path:
        path = self._path(symbol, interval, start, end)
        self.directory.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        try:
            with temporary.open("w", encoding="utf-8") as handle:
                for bar in sorted(bars, key=lambda item: item.timestamp):
                    if bar.symbol.upper() != symbol.upper():
                        raise DataValidationError("cache batch contains a different symbol")
                    payload = {
                        "symbol": bar.symbol,
                        "timestamp": bar.timestamp.astimezone(timezone.utc).isoformat(),
                        "open": str(bar.open), "high": str(bar.high),
                        "low": str(bar.low), "close": str(bar.close),
                        "volume": str(bar.volume),
                    }
                    handle.write(json.dumps(payload, separators=(",", ":")) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            temporary.replace(path)
        except (OSError, TypeError, ValueError) as exc:
            temporary.unlink(missing_ok=True)
            raise CacheError(f"could not write cache {path}: {exc}") from exc
        return path

    def load(
        self, symbol: str, interval: str,
        start: datetime | None = None, end: datetime | None = None,
    ) -> list[MarketBar]:
        path = self._path(symbol, interval, start, end)
        if start is not None and start.tzinfo is None:
            raise ValueError("start must be timezone-aware")
        if end is not None and end.tzinfo is None:
            raise ValueError("end must be timezone-aware")
        start_utc = start.astimezone(timezone.utc) if start else None
        end_utc = end.astimezone(timezone.utc) if end else None
        if path.exists():
            candidates = [path]
        else:
            prefix = f"{self._safe_key(symbol.upper())}_{self._safe_key(interval)}_"
            candidates = sorted(self.directory.glob(f"{prefix}*.jsonl")) if self.directory.exists() else []

        bars: list[MarketBar] = []
        try:
            for candidate in candidates:
                with candidate.open("r", encoding="utf-8") as handle:
                    for line_number, line in enumerate(handle, start=1):
                        try:
                            item = json.loads(line)
                            timestamp = datetime.fromisoformat(item["timestamp"])
                            if timestamp.tzinfo is None:
                                raise ValueError("timestamp is missing timezone")
                            timestamp = timestamp.astimezone(timezone.utc)
                            if start_utc and timestamp < start_utc:
                                continue
                            if end_utc and timestamp > end_utc:
                                continue
                            bars.append(MarketBar(
                                symbol=str(item["symbol"]), timestamp=timestamp,
                                open=Decimal(item["open"]), high=Decimal(item["high"]),
                                low=Decimal(item["low"]), close=Decimal(item["close"]),
                                volume=Decimal(item["volume"]),
                            ))
                        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
                            raise DataValidationError(
                                f"invalid cache record at {candidate}:{line_number}: {exc}"
                            ) from exc
        except OSError as exc:
            raise CacheError(f"could not read cache {path}: {exc}") from exc
        unique = {bar.timestamp: bar for bar in bars}
        return [unique[timestamp] for timestamp in sorted(unique)]
