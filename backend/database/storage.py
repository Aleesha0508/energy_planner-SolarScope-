# backend/database/storage.py

import json
import os
import threading
from pathlib import Path
from datetime import datetime, timezone

DATA_PATH = Path(__file__).parent / "sample_output.json"

# Flask answers requests in parallel, so only one may change the file at a time.
_lock = threading.Lock()


def load_data():
    """
    Load records and retain only the latest analysis
    for each building ID.
    """
    if not DATA_PATH.exists():
        return []

    # A damaged file raises an error here. Treating it as empty would let the
    # next save overwrite every stored building.
    with open(DATA_PATH, "r") as f:
        data = json.load(f)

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

    with _lock:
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
    with _lock:
        _write([])


def _write(data):
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Write a new file, then swap it in, so readers never see a half-written one.
    new_file = DATA_PATH.with_suffix(".tmp")
    with open(new_file, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(new_file, DATA_PATH)
