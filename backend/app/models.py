"""Database tables (proposal Tables 3.2 to 3.6). Times are stored as naive UTC."""
from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class User(Base):  # used from Phase 4b (login)
    __tablename__ = "users"
    user_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    email: Mapped[str] = mapped_column(String, unique=True)
    password_hash: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String)  # admin | operator


class StorageUnit(Base):
    __tablename__ = "storage_units"
    unit_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    location: Mapped[str] = mapped_column(String)
    produce_type: Mapped[str] = mapped_column(String)
    device_id: Mapped[str] = mapped_column(String)
    owner_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)


class SensorReading(Base):
    __tablename__ = "sensor_readings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reading_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    unit_id: Mapped[str] = mapped_column(ForeignKey("storage_units.unit_id"), index=True)
    device_id: Mapped[str] = mapped_column(String)
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True)
    seq: Mapped[int] = mapped_column(Integer, default=0)
    temperature_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    humidity_rh: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    mq135_raw: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    mq9_raw: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    object_temp_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    mlx_ambient_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    sensor_status: Mapped[Dict] = mapped_column(JSON)
    data_source: Mapped[str] = mapped_column(String)  # mock | device


class MlResult(Base):
    __tablename__ = "ml_results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    prediction_id: Mapped[str] = mapped_column(String, unique=True)
    reading_id: Mapped[str] = mapped_column(ForeignKey("sensor_readings.reading_id"), index=True)
    unit_id: Mapped[str] = mapped_column(String, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True)
    predicted_class: Mapped[str] = mapped_column(String)
    confidence: Mapped[float] = mapped_column(Float)
    probabilities: Mapped[Dict] = mapped_column(JSON)
    feature_vector: Mapped[Dict] = mapped_column(JSON)
    model_version: Mapped[str] = mapped_column(String)
    source: Mapped[str] = mapped_column(String)  # mock_simulator | trained_model
    validated: Mapped[bool] = mapped_column(Boolean, default=False)


class AlertRow(Base):
    __tablename__ = "alerts"
    alert_id: Mapped[str] = mapped_column(String, primary_key=True)
    unit_id: Mapped[str] = mapped_column(String, index=True)
    prediction_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    type: Mapped[str] = mapped_column(String)
    severity: Mapped[str] = mapped_column(String)
    message: Mapped[str] = mapped_column(String)
    recommended_action: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    acknowledged_by: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    notified_via: Mapped[List] = mapped_column(JSON)
    data_source: Mapped[str] = mapped_column(String)
