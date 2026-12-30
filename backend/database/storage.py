# backend/database/storage.py

import json
from pathlib import Path
from datetime import datetime, timezone

DATA_PATH = Path(__file__).parent / "sample_output.json"


def load_data():
    """
    Load records and retain only the latest analysis
    for each building ID.
    """
    if not DATA_PATH.exists():
        return []

    try:
        with open(DATA_PATH, "r") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return []

    if not isinstance(data, list):
        return []

    latest_records = {}

    for record in data:
        if not isinstance(record, dict):
            continue

        building_id = record.get("building_id")

        if not building_id:
            continue

        previous = latest_records.get(building_id)

        if previous is None or record.get("timestamp", "") >= previous.get("timestamp", ""):
            latest_records[building_id] = record

    return list(latest_records.values())


def save_record(record):
    """
    Insert a new building record or replace the
    existing record for the same building ID.
    """
    building_id = record.get("building_id", "unknown")

    updated_record = record.copy()
    updated_record["building_id"] = building_id
    updated_record["timestamp"] = datetime.now(timezone.utc).isoformat()

    data = [
        existing for existing in load_data()
        if existing.get("building_id") != building_id
    ]
    data.append(updated_record)
    _write(data)

    return updated_record


def clear_data():
    """
    Remove all stored buildings (used by the UI's Reset button).
    """
    _write([])


def _write(data):
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_PATH, "w") as f:
        json.dump(data, f, indent=2)
