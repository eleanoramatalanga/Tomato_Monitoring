"""
Train a Random Forest that matches the dashboard / backend contracts.

Classes (exact IDs used everywhere):
  normal, high_moisture_hazard, fruit_decay, mould_growth

Features (exact names / order from docs/CONTRACTS.md + src/config/features.ts):
  temperature_c, humidity_rh, mq135_raw, mq9_raw,
  object_temp_c, mlx_ambient_c, object_minus_ambient_c
"""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

RANDOM_STATE = 42
PER_CLASS = 2000
MODEL_VERSION = "rf-tomato-v3"

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
DATA = PROJECT.parent / "Final Year Project" / "Dataset"
ALT_DATA = PROJECT / "Dataset"

CLASSES = [
    "normal",
    "high_moisture_hazard",
    "fruit_decay",
    "mould_growth",
]
FEATURE_NAMES = [
    "temperature_c",
    "humidity_rh",
    "mq135_raw",
    "mq9_raw",
    "object_temp_c",
    "mlx_ambient_c",
    "object_minus_ambient_c",
]

CLASS_WINDOWS = {
    "normal": {
        "temperature_c": (10.0, 25.0),
        "humidity_rh": (50.0, 85.0),
        "mq135_raw": (600, 1100),
        "mq9_raw": (500, 950),
        "object_delta": (0.0, 0.4),
    },
    "high_moisture_hazard": {
        "temperature_c": (15.0, 28.0),
        "humidity_rh": (90.0, 99.0),
        "mq135_raw": (900, 1400),
        "mq9_raw": (700, 1100),
        "object_delta": (0.2, 0.6),
    },
    "fruit_decay": {
        "temperature_c": (24.0, 32.0),
        "humidity_rh": (75.0, 92.0),
        "mq135_raw": (2200, 3200),
        "mq9_raw": (1600, 2600),
        "object_delta": (1.2, 2.5),
    },
    "mould_growth": {
        "temperature_c": (20.0, 30.0),
        "humidity_rh": (85.0, 98.0),
        "mq135_raw": (1600, 2400),
        "mq9_raw": (900, 1400),
        "object_delta": (0.8, 1.6),
    },
}


def data_dir() -> Path:
    if DATA.exists():
        return DATA
    if ALT_DATA.exists():
        return ALT_DATA
    raise FileNotFoundError(
        f"Dataset folder not found.\nTried:\n  {DATA}\n  {ALT_DATA}\n"
        "Place environmental2025.csv and Tomato D*.csv there, or set paths in this script."
    )


def load_climate(rng: np.random.Generator) -> pd.DataFrame:
    d = data_dir()
    env = pd.read_csv(d / "environmental2025.csv")[["temperature", "humidity"]].dropna()
    env = env.rename(columns={"temperature": "temperature_c", "humidity": "humidity_rh"})

    fresh = d / "FreshLab-Tomato_Dataset_v1.0" / "metadata" / "environmental_readings.csv"
    if fresh.exists():
        fl = pd.read_csv(fresh)
        hum = fl["relative_humidity_percent"].dropna()
        temps = []
        for cond in fl.loc[hum.index, "storage_condition"]:
            lo, hi = {"refrigerated": (4, 10), "ambient": (18, 26), "outdoor": (15, 35)}.get(cond, (18, 26))
            temps.append(float(rng.uniform(lo, hi)))
        extra = pd.DataFrame({"temperature_c": temps, "humidity_rh": hum.to_numpy()})
        env = pd.concat([env, extra], ignore_index=True)
    return env


def sample_in_window(series: pd.Series, lo: float, hi: float, n: int, rng: np.random.Generator) -> np.ndarray:
    cand = series[(series >= lo) & (series <= hi)]
    if len(cand) < max(20, n // 50):
        base = series.sample(n=n, replace=True, random_state=int(rng.integers(0, 1_000_000))).to_numpy(dtype=float)
        base = np.clip(base, lo - (hi - lo) * 0.2, hi + (hi - lo) * 0.2)
        mask = (base < lo) | (base > hi)
        base[mask] = rng.uniform(lo, hi, size=int(mask.sum()))
        return base
    return cand.sample(n=n, replace=True, random_state=int(rng.integers(0, 1_000_000))).to_numpy(dtype=float)


def build_dataset(climate: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    for cls in CLASSES:
        w = CLASS_WINDOWS[cls]
        n = PER_CLASS
        t = sample_in_window(climate["temperature_c"], *w["temperature_c"], n, rng)
        h = sample_in_window(climate["humidity_rh"], *w["humidity_rh"], n, rng)
        mq135 = rng.integers(w["mq135_raw"][0], w["mq135_raw"][1] + 1, size=n)
        mq9 = rng.integers(w["mq9_raw"][0], w["mq9_raw"][1] + 1, size=n)
        delta = rng.uniform(*w["object_delta"], size=n)
        ambient_offset = rng.uniform(0.1, 0.5, size=n)
        object_temp = t + delta
        mlx_ambient = t + ambient_offset
        rows.append(
            pd.DataFrame(
                {
                    "temperature_c": np.round(t, 2),
                    "humidity_rh": np.round(np.clip(h, 0, 100), 2),
                    "mq135_raw": mq135,
                    "mq9_raw": mq9,
                    "object_temp_c": np.round(object_temp, 2),
                    "mlx_ambient_c": np.round(mlx_ambient, 2),
                    "object_minus_ambient_c": np.round(object_temp - mlx_ambient, 2),
                    "label": cls,
                }
            )
        )
    return pd.concat(rows, ignore_index=True).sample(frac=1.0, random_state=RANDOM_STATE).reset_index(drop=True)


def main() -> None:
    rng = np.random.default_rng(RANDOM_STATE)
    climate = load_climate(rng)
    print("Climate rows available:", len(climate))

    df = build_dataset(climate, rng)
    print("Class counts:\n", df["label"].value_counts())

    out_dir = ROOT / "outputs"
    model_dir = ROOT / "models"
    out_dir.mkdir(exist_ok=True)
    model_dir.mkdir(exist_ok=True)
    df.to_csv(out_dir / "fused_labelled_dataset.csv", index=False)

    X = df[FEATURE_NAMES]
    y = df["label"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
    )

    scaler = MinMaxScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    rf.fit(X_train_s, y_train)
    pred = rf.predict(X_test_s)
    print(classification_report(y_test, pred, labels=CLASSES))

    bundle = {
        "model": rf,
        "scaler": scaler,
        "features": FEATURE_NAMES,
        "classes": CLASSES,
        "model_version": MODEL_VERSION,
        "class_windows": CLASS_WINDOWS,
    }
    joblib.dump(bundle, model_dir / "rf_bundle.joblib")
    joblib.dump(rf, model_dir / "rf_tomato_spoilage.joblib")
    joblib.dump(scaler, model_dir / "minmax_scaler.joblib")
    joblib.dump(CLASSES, model_dir / "label_classes.joblib")
    joblib.dump(FEATURE_NAMES, model_dir / "feature_names.joblib")
    print("Saved:", model_dir / "rf_bundle.joblib")


if __name__ == "__main__":
    main()
