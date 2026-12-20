"""
TomatoGuard backend (Phase 4a).
Run from the backend folder:  python -m uvicorn app.main:app --reload
Test page:                    http://localhost:8000/docs
"""
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Optional

import subprocess
import sys
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import collector, services
from .config import CORS_ORIGIN_REGEX
from .db import Base, SessionLocal, engine, get_db
from .models import AlertRow, MlResult, SensorReading, StorageUnit
from .predictor import DEFAULT_MODEL_PATH, MockPredictor, RandomForestPredictor
from .schemas import AlertUpdate, ReadingIn, SessionLabel

REPO_ROOT = Path(__file__).resolve().parents[2]
predictor = None


def load_predictor():
    global predictor
    try:
        predictor = RandomForestPredictor()
    except FileNotFoundError as exc:
        print(f"[main] {exc}")
        print("[main] Falling back to MockPredictor (simulator mock_hint only).")
        predictor = MockPredictor()
    return predictor


load_predictor()

DEMO_UNITS = [
    StorageUnit(unit_id="unitA", name="Storage Unit A", location="Demo store room", produce_type="Tomatoes", device_id="esp32-demo-01"),
    StorageUnit(unit_id="unitB", name="Storage Unit B", location="Demo store room", produce_type="Tomatoes", device_id="esp32-demo-02"),
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(StorageUnit)) is None:
            db.add_all(DEMO_UNITS)
            db.commit()
    yield


app = FastAPI(title="TomatoGuard API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origin_regex=CORS_ORIGIN_REGEX, allow_methods=["*"], allow_headers=["*"],
)


def _unit_or_404(db: Session, unit_id: str) -> StorageUnit:
    unit = db.get(StorageUnit, unit_id)
    if unit is None:
        raise HTTPException(404, f"Unknown unit '{unit_id}'")
    return unit


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/readings", status_code=201)
def ingest(payload: ReadingIn, db: Session = Depends(get_db)):
    """Accepts one sensor reading. MQTT will deliver readings through the same function in Phase 5."""
    try:
        return services.ingest_reading(db, payload, predictor)
    except services.UnitNotFound:
        raise HTTPException(404, f"Unknown unit '{payload.unit_id}'")


@app.get("/api/units")
def units(db: Session = Depends(get_db)):
    return [services.unit_dict(u) for u in db.scalars(select(StorageUnit))]


@app.get("/api/units/{unit_id}/device-status")
def device_status(unit_id: str, db: Session = Depends(get_db)):
    return services.device_status(db, _unit_or_404(db, unit_id))


@app.get("/api/units/{unit_id}/latest")
def latest(unit_id: str, db: Session = Depends(get_db)):
    _unit_or_404(db, unit_id)
    row = db.scalar(select(SensorReading).where(SensorReading.unit_id == unit_id)
                    .order_by(SensorReading.timestamp.desc()))
    if row is None:
        raise HTTPException(404, "No readings yet")
    return services.snapshot(db, row)


@app.get("/api/units/{unit_id}/history")
def history(unit_id: str, hours: float = 6, db: Session = Depends(get_db)):
    """Oldest first. Each point is a reading with its prediction (null if there is none)."""
    _unit_or_404(db, unit_id)
    since = services.utcnow() - timedelta(hours=hours)
    rows = db.scalars(select(SensorReading).where(SensorReading.unit_id == unit_id, SensorReading.timestamp >= since)
                      .order_by(SensorReading.timestamp)).all()
    preds = {m.reading_id: m for m in db.scalars(select(MlResult).where(MlResult.unit_id == unit_id, MlResult.timestamp >= since))}
    return [{"reading": services.reading_dict(r), "prediction": services.prediction_dict(preds.get(r.reading_id))} for r in rows]


@app.get("/api/alerts")
def alerts(unit_id: Optional[str] = None, db: Session = Depends(get_db)):
    q = select(AlertRow).order_by(AlertRow.created_at.desc())
    if unit_id:
        q = q.where(AlertRow.unit_id == unit_id)
    return [services.alert_dict(a) for a in db.scalars(q)]


@app.patch("/api/alerts/{alert_id}")
def update_alert(alert_id: str, body: AlertUpdate, db: Session = Depends(get_db)):
    alert = db.get(AlertRow, alert_id)
    if alert is None:
        raise HTTPException(404, "Alert not found")
    alert.status = body.status
    alert.acknowledged_by = alert.acknowledged_by or "system"  # real user names arrive with login (4b)
    if body.status == "resolved":
        alert.resolved_at = services.utcnow()
    db.commit()
    return services.alert_dict(alert)


@app.get("/api/collection")
def collection_status():
    return collector.status()


@app.put("/api/collection/label")
def set_collection_label(body: SessionLabel):
    try:
        collector.set_session_label(body.label)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return collector.status()


@app.post("/api/collection/label-unlabelled")
def label_unlabelled(body: SessionLabel):
    if not body.label:
        raise HTTPException(400, "label is required")
    try:
        changed = collector.apply_label_to_unlabelled(body.label)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    result = collector.status()
    result["rows_labelled_now"] = changed
    return result


@app.get("/api/collection/dataset.csv")
def download_dataset():
    collector.ensure_dir()
    if not collector.DATASET_CSV.exists():
        raise HTTPException(404, "No collection CSV yet")
    return FileResponse(
        collector.DATASET_CSV,
        media_type="text/csv",
        filename="tomatoguard_dataset.csv",
    )


@app.get("/api/model")
def model_status():
    version = getattr(predictor, "model_version", "mock-0")
    source = "trained_model" if predictor.__class__.__name__ == "RandomForestPredictor" else "mock_simulator"
    return {
        "model_path": str(DEFAULT_MODEL_PATH),
        "model_exists": DEFAULT_MODEL_PATH.exists(),
        "model_version": version,
        "source": source,
    }


@app.post("/api/model/reload")
def reload_model():
    load_predictor()
    return model_status()


@app.post("/api/model/retrain")
def retrain_model():
    """Retrain from labelled CSV rows only. Unlabelled rows are ignored."""
    script = REPO_ROOT / "ml" / "train_from_csv.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--csv", str(collector.DATASET_CSV)],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    if proc.returncode != 0:
        raise HTTPException(400, proc.stderr or proc.stdout or "retrain failed")
    load_predictor()
    return {"ok": True, "log": proc.stdout, "model": model_status()}
