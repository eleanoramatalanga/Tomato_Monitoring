"""Request bodies. Response shapes match the dashboard's TypeScript types (snake_case)."""
from datetime import datetime
from typing import Dict, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from .config import CLASSES, SENSOR_IDS

SensorStatus = Literal["ok", "missing", "out_of_range"]


class ReadingIn(BaseModel):
    """One sensor reading, as published by the ESP32 (or the simulator)."""

    schema_version: Literal[1] = 1
    reading_id: Optional[str] = None
    unit_id: str
    device_id: str
    timestamp: Optional[datetime] = None  # server time is used if the device has no clock
    seq: int = 0
    temperature_c: Optional[float] = None
    humidity_rh: Optional[float] = Field(None, ge=0, le=100)
    mq135_raw: Optional[int] = Field(None, ge=0, le=4095)  # ESP32 12-bit ADC
    mq9_raw: Optional[int] = Field(None, ge=0, le=4095)
    object_temp_c: Optional[float] = None
    mlx_ambient_c: Optional[float] = None
    sensor_status: Dict[str, SensorStatus] = Field(default_factory=lambda: {s: "ok" for s in SENSOR_IDS})
    data_source: Literal["mock", "device"] = "device"
    # Only the simulator may send this; ignored by RandomForestPredictor.
    mock_hint: Optional[str] = None
    # Optional human label for this reading (training). Empty until labelled.
    label: Optional[str] = None

    @field_validator("mock_hint")
    @classmethod
    def _known_class(cls, v):
        if v is not None and v not in CLASSES:
            raise ValueError(f"mock_hint must be one of {list(CLASSES)}")
        return v

    @field_validator("label")
    @classmethod
    def _known_label(cls, v):
        if v is not None and v not in CLASSES:
            raise ValueError(f"label must be one of {list(CLASSES)}")
        return v

    @model_validator(mode="after")
    def _no_hint_on_real_data(self):
        if self.mock_hint and self.data_source != "mock":
            raise ValueError("mock_hint is only allowed when data_source is 'mock'")
        return self


class AlertUpdate(BaseModel):
    status: Literal["acknowledged", "resolved"]


class SessionLabel(BaseModel):
    """Set the observed storage class for new readings. Use null to stop auto-labelling."""
    label: Optional[str] = None

    @field_validator("label")
    @classmethod
    def _known_label(cls, v):
        if v is not None and v not in CLASSES:
            raise ValueError(f"label must be one of {list(CLASSES)}")
        return v
