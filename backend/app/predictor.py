"""
Predictor interface.
- MockPredictor: demo-only (uses mock_hint). Kept for offline demos.
- RandomForestPredictor: loads ml/models/rf_bundle.joblib and classifies real feature vectors.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import joblib
import numpy as np
import pandas as pd

from .config import CLASSES, FEATURE_NAMES

DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[2] / "ml" / "models" / "rf_bundle.joblib"


@dataclass
class PredictionResult:
    predicted_class: str
    confidence: float
    probabilities: dict[str, float]
    model_version: str
    source: str  # mock_simulator | trained_model
    validated: bool


class Predictor(Protocol):
    def predict(self, features: dict[str, float], mock_hint: str | None) -> PredictionResult | None: ...


class MockPredictor:
    """
    NOT a model. It pretends to classify only when the simulator says which class to show
    (mock_hint). Real device readings get no prediction until a trained model exists.
    """

    def predict(self, features, mock_hint):
        if mock_hint is None:
            return None
        top = round(0.72 + random.random() * 0.22, 3)
        others = [c for c in CLASSES if c != mock_hint]
        weights = [random.random() + 0.05 for _ in others]
        total = sum(weights)
        probs = {mock_hint: top}
        probs.update({c: round((1 - top) * w / total, 3) for c, w in zip(others, weights)})
        return PredictionResult(mock_hint, top, probs, "mock-0", "mock_simulator", False)


class RandomForestPredictor:
    """Loads the trained Random Forest bundle and scores every complete feature vector."""

    def __init__(self, model_path: Path | str | None = None):
        path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
        if not path.exists():
            raise FileNotFoundError(
                f"Trained model not found at {path}. Run: python ml/train_model.py"
            )
        bundle = joblib.load(path)
        self.model = bundle["model"]
        self.scaler = bundle["scaler"]
        self.features = list(bundle.get("features") or FEATURE_NAMES)
        self.model_version = bundle.get("model_version", "rf-tomato")
        # Keep a stable class list for the API even if sklearn order differs
        self.class_ids = list(bundle.get("classes") or CLASSES.keys())
        missing = [f for f in self.features if f not in FEATURE_NAMES and f not in self.features]
        _ = missing  # features are defined by the bundle; backend sends FEATURE_NAMES
        print(f"[predictor] loaded {path.name} version={self.model_version} features={self.features}")

    def predict(self, features: dict[str, float] | None, mock_hint: str | None = None) -> PredictionResult | None:
        # mock_hint is ignored: the model decides from sensor values (needed to demo before ESP32)
        if not features:
            return None
        try:
            row = [float(features[name]) for name in self.features]
        except KeyError as exc:
            raise KeyError(f"Feature vector missing {exc.args[0]}; got {sorted(features)}") from exc

        frame = pd.DataFrame([row], columns=self.features)
        x = self.scaler.transform(frame)
        proba = self.model.predict_proba(x)[0]
        label_order = list(self.model.classes_)
        probs = {cls: 0.0 for cls in self.class_ids}
        for cls, p in zip(label_order, proba):
            probs[str(cls)] = round(float(p), 4)
        # Renormalise tiny rounding drift
        total = sum(probs.values()) or 1.0
        probs = {k: round(v / total, 4) for k, v in probs.items()}
        predicted = max(probs, key=probs.get)
        confidence = probs[predicted]
        return PredictionResult(
            predicted_class=predicted,
            confidence=float(confidence),
            probabilities=probs,
            model_version=self.model_version,
            source="trained_model",
            validated=False,  # flip to True after real ESP32 hold-out evaluation
        )
