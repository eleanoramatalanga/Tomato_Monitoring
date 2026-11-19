"""
Settings and shared definitions.
KEEP IN SYNC with the dashboard (src/config/classes.ts, features.ts, sampling.ts) and docs/CONTRACTS.md.
"""
import os
from pathlib import Path

DATABASE_URL = os.getenv(
    "TOMATOGUARD_DB",
    f"sqlite:///{Path(__file__).resolve().parent.parent / 'tomatoguard.db'}",
)

SAMPLING_INTERVAL_S = 60
OFFLINE_AFTER_MISSED = 3  # design default: no data for 3 intervals means offline

# 4-class configuration. Severity is a UI design default, not a validated threshold.
CLASSES = {
    "normal_storage": {"label": "Normal Storage", "action": "Continue monitoring", "severity": "info"},
    "high_moisture_risk": {"label": "High Moisture Risk", "action": "Increase ventilation", "severity": "warning"},
    "mold_growth": {"label": "Mold Growth", "action": "Inspect affected products", "severity": "critical"},
    "fruit_decay": {"label": "Fruit Decay", "action": "Remove spoiled produce", "severity": "critical"},
}

# Provisional model inputs (order matters once a real model is trained).
FEATURE_NAMES = [
    "temperature_c", "humidity_rh", "mq135_raw", "mq9_raw",
    "object_temp_c", "mlx_ambient_c", "object_minus_ambient_c",
]

SENSOR_IDS = ["dht11", "mq135", "mq9", "mlx90614"]

# Dashboard origins allowed to call the API (dev only).
CORS_ORIGIN_REGEX = r"http://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+):\d+"
