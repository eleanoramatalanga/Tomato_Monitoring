"""Append every ingested reading to an Excel-friendly CSV for later labelled retraining."""
from __future__ import annotations

import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .config import CLASSES, FEATURE_NAMES

COLLECTED_DIR = Path(
    os.getenv(
        "TOMATOGUARD_COLLECTED",
        str(Path(__file__).resolve().parent.parent / "data" / "collected"),
    )
)
DATASET_CSV = COLLECTED_DIR / "dataset.csv"
SESSION_JSON = COLLECTED_DIR / "session.json"

CSV_COLUMNS = [
    "timestamp",
    "unit_id",
    "reading_id",
    "device_id",
    "data_source",
    *FEATURE_NAMES,
    "predicted_class",
    "label",
]


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def ensure_dir() -> None:
    COLLECTED_DIR.mkdir(parents=True, exist_ok=True)
    if not DATASET_CSV.exists():
        with DATASET_CSV.open("w", newline="", encoding="utf-8-sig") as fh:
            csv.DictWriter(fh, fieldnames=CSV_COLUMNS).writeheader()


def read_session_label() -> Optional[str]:
    if not SESSION_JSON.exists():
        return None
    try:
        data = json.loads(SESSION_JSON.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    label = data.get("label")
    return label if label in CLASSES else None


def set_session_label(label: Optional[str]) -> Optional[str]:
    ensure_dir()
    if label is not None and label not in CLASSES:
        raise ValueError(f"label must be one of {list(CLASSES)}")
    SESSION_JSON.write_text(
        json.dumps({"label": label, "updated_at": utcnow_iso()}, indent=2),
        encoding="utf-8",
    )
    return label


def append_reading(
    *,
    timestamp: str,
    unit_id: str,
    reading_id: str,
    device_id: str,
    data_source: str,
    features: Optional[dict],
    predicted_class: Optional[str],
    label: Optional[str] = None,
) -> None:
    """Write one CSV row. `label` stays empty until a human assigns a class."""
    ensure_dir()
    features = features or {}
    session_label = label if label in CLASSES else read_session_label()
    row = {
        "timestamp": timestamp,
        "unit_id": unit_id,
        "reading_id": reading_id,
        "device_id": device_id,
        "data_source": data_source,
        "predicted_class": predicted_class or "",
        "label": session_label or "",
    }
    for name in FEATURE_NAMES:
        row[name] = features.get(name, "")
    with DATASET_CSV.open("a", newline="", encoding="utf-8-sig") as fh:
        csv.DictWriter(fh, fieldnames=CSV_COLUMNS).writerow(row)


def load_rows() -> list[dict]:
    ensure_dir()
    with DATASET_CSV.open("r", newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def write_rows(rows: list[dict]) -> None:
    ensure_dir()
    with DATASET_CSV.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in CSV_COLUMNS})


def apply_label_to_unlabelled(label: str) -> int:
    """Fill blank labels with the current observed class. Does not overwrite existing labels."""
    if label not in CLASSES:
        raise ValueError(f"label must be one of {list(CLASSES)}")
    rows = load_rows()
    changed = 0
    for row in rows:
        if not (row.get("label") or "").strip():
            row["label"] = label
            changed += 1
    write_rows(rows)
    return changed


def status() -> dict:
    ensure_dir()
    rows = load_rows()
    labelled = [r for r in rows if (r.get("label") or "").strip() in CLASSES]
    counts = {c: 0 for c in CLASSES}
    for r in labelled:
        counts[r["label"]] += 1
    return {
        "dataset_csv": str(DATASET_CSV),
        "rows": len(rows),
        "labelled_rows": len(labelled),
        "unlabelled_rows": len(rows) - len(labelled),
        "label_counts": counts,
        "session_label": read_session_label(),
        "classes": list(CLASSES),
    }
