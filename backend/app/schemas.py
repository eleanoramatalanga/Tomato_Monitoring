"""Request bodies. Response shapes match the dashboard's TypeScript types (snake_case)."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from .config import CLASSES, SENSOR_IDS

SensorStatus = Literal["ok", "missing", "out_of_range"]


class ReadingIn(BaseModel):
    """One sensor reading, as published by the ESP32 (or the simulator)."""

    schema_version: Literal[1] = 1
    reading_id: str | None = None
    unit_id: str
    device_id: str
    timestamp: datetime | None = None  # server time is used if the device has no clock
    seq: int = 0
    temperature_c: float | None = None
    humidity_rh: float | None = Field(None, ge=0, le=100)
    mq135_raw: int | None = Field(None, ge=0, le=4095)  # ESP32 12-bit ADC
    mq9_raw: int | None = Field(None, ge=0, le=4095)
    object_temp_c: float | None = None
    mlx_ambient_c: float | None = None
    sensor_status: dict[str, SensorStatus] = Field(default_factory=lambda: {s: "ok" for s in SENSOR_IDS})
    data_source: Literal["mock", "device"] = "device"
    # Only the simulator may send this; it tells the MOCK predictor which class to pretend.
    mock_hint: str | None = None

    @field_validator("mock_hint")
    @classmethod
    def _known_class(cls, v):
        if v is not None and v not in CLASSES:
            raise ValueError(f"mock_hint must be one of {list(CLASSES)}")
        return v

    @model_validator(mode="after")
    def _no_hint_on_real_data(self):
        if self.mock_hint and self.data_source != "mock":
            raise ValueError("mock_hint is only allowed when data_source is 'mock'")
        return self


class AlertUpdate(BaseModel):
    status: Literal["acknowledged", "resolved"]
