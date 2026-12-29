"""JSONL persistence for historical paper-trading run results."""

import json
from dataclasses import asdict
from datetime import datetime
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any

from zero_trader.paper_trading.engine import PaperRunResult


def _json_default(value: Any) -> str:
    if isinstance(value, (Decimal, datetime, Enum)):
        return str(value.value if isinstance(value, Enum) else value)
    raise TypeError(f"unsupported journal value: {type(value).__name__}")


def write_run_journal(path: str | Path, result: PaperRunResult) -> int:
    """Write one run as JSONL records; return the number of records written."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = [{"type": "run_summary", "final_snapshot": asdict(result.final_snapshot)}]
    records.extend({"type": "trade_event", **asdict(event)} for event in result.events)
    records.extend({"type": "portfolio_snapshot", "index": index, "snapshot": asdict(snapshot)}
                   for index, snapshot in enumerate(result.snapshots))
    with target.open("w", encoding="utf-8", newline="\\n") as handle:
        for record in records:
            handle.write(json.dumps(record, default=_json_default, sort_keys=True) + "\\n")
    return len(records)


def read_run_journal(path: str | Path) -> list[dict[str, Any]]:
    """Read JSONL records from a journal created by write_run_journal."""
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]
