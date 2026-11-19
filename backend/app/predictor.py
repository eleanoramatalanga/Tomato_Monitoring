"""
Predictor interface. Phase 6 adds a RandomForestPredictor that loads the trained model;
nothing else in the server changes.
"""
import random
from dataclasses import dataclass
from typing import Protocol

from .config import CLASSES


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
