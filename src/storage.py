"""Local JSON storage for confirmed records.

Records live only on this device, in ``data/records.json`` (git-ignored).
"""

import json
from datetime import datetime, timezone
from pathlib import Path

RECORDS_PATH = Path(__file__).resolve().parent.parent / "data" / "records.json"


def load_records() -> list[dict]:
    """Return saved records, or an empty list when none exist."""
    if not RECORDS_PATH.exists():
        return []
    try:
        data = json.loads(RECORDS_PATH.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return []
    return data if isinstance(data, list) else []


def save_record(record: dict) -> dict:
    """Append one confirmed record and return it (with id and timestamp)."""
    records = load_records()
    stored = {
        "id": len(records) + 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        **record,
    }
    records.append(stored)
    RECORDS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RECORDS_PATH.write_text(
        json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return stored


def clear_records() -> None:
    """Delete all locally saved records."""
    if RECORDS_PATH.exists():
        RECORDS_PATH.unlink()
