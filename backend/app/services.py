"""The ingest pipeline and the helpers that shape database rows into API responses."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import collector
from .config import CLASSES, FEATURE_NAMES, OFFLINE_AFTER_MISSED, SAMPLING_INTERVAL_S, SENSOR_IDS
from .models import AlertRow, MlResult, SensorReading, StorageUnit
from .predictor import Predictor
from .schemas import ReadingIn


class UnitNotFound(LookupError):
    pass


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)  # naive UTC, as stored


def iso(dt: datetime | None) -> str | None:
    return None if dt is None else dt.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


def build_feature_vector(r: SensorReading) -> dict[str, float] | None:
    """Same recipe as the dashboard (src/lib/features.ts). None if any input is missing."""
    needed = [r.temperature_c, r.humidity_rh, r.mq135_raw, r.mq9_raw, r.object_temp_c, r.mlx_ambient_c]
    if any(v is None for v in needed):
        return None
    vec = {
        "temperature_c": r.temperature_c, "humidity_rh": r.humidity_rh,
        "mq135_raw": r.mq135_raw, "mq9_raw": r.mq9_raw,
        "object_temp_c": r.object_temp_c, "mlx_ambient_c": r.mlx_ambient_c,
        "object_minus_ambient_c": round(r.object_temp_c - r.mlx_ambient_c, 2),
    }
    return {k: vec[k] for k in FEATURE_NAMES}


# ---- row -> response dicts -------------------------------------------------

def reading_dict(r: SensorReading) -> dict:
    return {
        "schema_version": 1, "reading_id": r.reading_id, "unit_id": r.unit_id, "device_id": r.device_id,
        "timestamp": iso(r.timestamp), "seq": r.seq, "temperature_c": r.temperature_c,
        "humidity_rh": r.humidity_rh, "mq135_raw": r.mq135_raw, "mq9_raw": r.mq9_raw,
        "object_temp_c": r.object_temp_c, "mlx_ambient_c": r.mlx_ambient_c,
        "sensor_status": r.sensor_status, "data_source": r.data_source,
    }


def prediction_dict(m: MlResult | None) -> dict | None:
    if m is None:
        return None
    return {
        "prediction_id": m.prediction_id, "reading_id": m.reading_id, "unit_id": m.unit_id,
        "timestamp": iso(m.timestamp), "predicted_class": m.predicted_class, "confidence": m.confidence,
        "probabilities": m.probabilities, "feature_vector": m.feature_vector,
        "model_version": m.model_version, "source": m.source, "validated": m.validated,
    }


def alert_dict(a: AlertRow) -> dict:
    return {
        "alert_id": a.alert_id, "unit_id": a.unit_id, "prediction_id": a.prediction_id, "type": a.type,
        "severity": a.severity, "message": a.message, "recommended_action": a.recommended_action,
        "status": a.status, "created_at": iso(a.created_at), "acknowledged_by": a.acknowledged_by,
        "resolved_at": iso(a.resolved_at), "notified_via": a.notified_via, "data_source": a.data_source,
    }


def unit_dict(u: StorageUnit) -> dict:
    return {"unit_id": u.unit_id, "name": u.name, "location": u.location,
            "produce_type": u.produce_type, "device_id": u.device_id}


def snapshot(db: Session, r: SensorReading) -> dict:
    m = db.scalar(select(MlResult).where(MlResult.reading_id == r.reading_id))
    return {"reading": reading_dict(r), "prediction": prediction_dict(m)}


# ---- the pipeline ----------------------------------------------------------

def ingest_reading(db: Session, p: ReadingIn, predictor: Predictor) -> dict:
    """validate (done by ReadingIn) -> store -> features -> predict -> store -> alert."""
    if db.get(StorageUnit, p.unit_id) is None:
        raise UnitNotFound(p.unit_id)

    reading_id = p.reading_id or f"{p.unit_id}-{uuid.uuid4().hex[:10]}"
    existing = db.scalar(select(SensorReading).where(SensorReading.reading_id == reading_id))
    if existing:  # a re-sent message (e.g. MQTT retry) must not create duplicates
        return snapshot(db, existing)

    ts = p.timestamp or utcnow()
    if ts.tzinfo is not None:
        ts = ts.astimezone(timezone.utc).replace(tzinfo=None)

    row = SensorReading(
        reading_id=reading_id, unit_id=p.unit_id, device_id=p.device_id, timestamp=ts, seq=p.seq,
        temperature_c=p.temperature_c, humidity_rh=p.humidity_rh, mq135_raw=p.mq135_raw,
        mq9_raw=p.mq9_raw, object_temp_c=p.object_temp_c, mlx_ambient_c=p.mlx_ambient_c,
        sensor_status={s: p.sensor_status.get(s, "missing") for s in SENSOR_IDS}, data_source=p.data_source,
    )
    db.add(row)
    db.flush()

    features = build_feature_vector(row)
    result = predictor.predict(features, p.mock_hint) if features else None
    if result:
        db.add(MlResult(
            prediction_id=f"pred-{reading_id}", reading_id=reading_id, unit_id=p.unit_id, timestamp=ts,
            predicted_class=result.predicted_class, confidence=result.confidence,
            probabilities=result.probabilities, feature_vector=features, model_version=result.model_version,
            source=result.source, validated=result.validated,
        ))
        _raise_alert_if_needed(db, p.unit_id, result.predicted_class, f"pred-{reading_id}", row.data_source)
    db.commit()
    collector.append_reading(
        timestamp=iso(ts) or "",
        unit_id=p.unit_id,
        reading_id=reading_id,
        device_id=p.device_id,
        data_source=p.data_source,
        features=features,
        predicted_class=result.predicted_class if result else None,
        label=p.label,
    )
    return snapshot(db, row)


def _raise_alert_if_needed(db: Session, unit_id: str, cls: str, prediction_id: str, data_source: str) -> None:
    if cls == "normal":
        return
    info = CLASSES[cls]
    message = f"{info['label']} detected"
    already = db.scalar(select(AlertRow).where(
        AlertRow.unit_id == unit_id, AlertRow.status == "active", AlertRow.message == message))
    if already:
        return
    db.add(AlertRow(
        alert_id=f"alert-{uuid.uuid4().hex[:10]}", unit_id=unit_id, prediction_id=prediction_id,
        type="spoilage_class", severity=info["severity"], message=message, recommended_action=info["action"],
        status="active", created_at=utcnow(), notified_via=["dashboard"], data_source=data_source,
    ))


def device_status(db: Session, unit: StorageUnit) -> dict:
    last = db.scalar(select(SensorReading).where(SensorReading.unit_id == unit.unit_id)
                     .order_by(SensorReading.timestamp.desc()))
    online = bool(last) and (utcnow() - last.timestamp) <= timedelta(seconds=SAMPLING_INTERVAL_S * OFFLINE_AFTER_MISSED)
    return {
        "unit_id": unit.unit_id, "device_id": unit.device_id, "online": online,
        "last_seen": iso(last.timestamp) if last else None, "sampling_interval_s": SAMPLING_INTERVAL_S,
        "calibration": {s: "not_calibrated" for s in SENSOR_IDS},
    }
