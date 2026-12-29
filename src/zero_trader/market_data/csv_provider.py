"""Historical OHLCV provider backed by a local CSV file."""

import csv
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from zero_trader.domain import MarketBar
from zero_trader.market_data.errors import DataValidationError


_REQUIRED_COLUMNS = {"timestamp", "open", "high", "low", "close", "volume"}


def _parse_timestamp(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise DataValidationError(f"invalid timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _parse_decimal(value: str, field: str, line: int) -> Decimal:
    try:
        number = Decimal(value.strip())
    except (InvalidOperation, AttributeError) as exc:
        raise DataValidationError(f"line {line}: invalid {field}: {value!r}") from exc
    if not number.is_finite():
        raise DataValidationError(f"line {line}: {field} must be finite")
    return number


class CsvHistoricalProvider:
    """Read normalized OHLCV data from CSV without third-party dependencies.

    Required headers: timestamp,open,high,low,close,volume
    Optional header: symbol. If absent, the requested symbol is assigned.
    Naive timestamps are interpreted as UTC; timezone-aware timestamps are
    converted to UTC. Rows are returned in chronological order.
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def get_historical_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str = "1m",
    ) -> list[MarketBar]:
        del interval  # CSV rows are assumed to already match the requested interval.
        if not symbol.strip():
            raise ValueError("symbol must not be empty")
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("start and end must be timezone-aware")
        if start > end:
            raise ValueError("start must not be after end")
        if not self.path.is_file():
            raise FileNotFoundError(self.path)

        start_utc, end_utc = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
        bars: list[MarketBar] = []
        seen: set[datetime] = set()

        try:
            with self.path.open("r", newline="", encoding="utf-8-sig") as handle:
                reader = csv.DictReader(handle)
                columns = set(reader.fieldnames or [])
                missing = _REQUIRED_COLUMNS - columns
                if missing:
                    raise DataValidationError(
                        f"CSV missing required columns: {', '.join(sorted(missing))}"
                    )
                for line, row in enumerate(reader, start=2):
                    row_symbol = (row.get("symbol") or symbol).strip()
                    if row_symbol.upper() != symbol.upper():
                        continue
                    timestamp = _parse_timestamp(row["timestamp"])
                    if not start_utc <= timestamp <= end_utc:
                        continue
                    if timestamp in seen:
                        raise DataValidationError(
                            f"duplicate timestamp for {symbol} at {timestamp.isoformat()}"
                        )
                    seen.add(timestamp)
                    try:
                        bar = MarketBar(
                            symbol=symbol.upper(),
                            timestamp=timestamp,
                            open=_parse_decimal(row["open"], "open", line),
                            high=_parse_decimal(row["high"], "high", line),
                            low=_parse_decimal(row["low"], "low", line),
                            close=_parse_decimal(row["close"], "close", line),
                            volume=_parse_decimal(row["volume"], "volume", line),
                        )
                    except ValueError as exc:
                        raise DataValidationError(f"line {line}: {exc}") from exc
                    bars.append(bar)
        except OSError as exc:
            raise DataValidationError(f"could not read CSV {self.path}: {exc}") from exc

        return sorted(bars, key=lambda bar: bar.timestamp)
