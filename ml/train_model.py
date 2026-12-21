"""
Train a Random Forest that matches the dashboard / backend contracts.

Classes (exact IDs used everywhere):
  normal, high_moisture_hazard, fruit_decay, mould_growth

Features (exact names / order from docs/CONTRACTS.md + src/config/features.ts):
  temperature_c, humidity_rh, mq135_raw, mq9_raw,
  object_temp_c, mlx_ambient_c, object_minus_ambient_c

Prefers ml/outputs/project_training_dataset.csv from compile_dataset.py.
"""
from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

RANDOM_STATE = 42
MODEL_VERSION = "rf-tomato-v4-compiled"

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
COMPILED_CSV = ROOT / "outputs" / "project_training_dataset.csv"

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


def load_training_frame() -> pd.DataFrame:
    if not COMPILED_CSV.exists():
        raise FileNotFoundError(
            f"Compiled dataset not found: {COMPILED_CSV}\n"
            "Run: python ml/compile_dataset.py"
        )
    df = pd.read_csv(COMPILED_CSV)
    missing = [c for c in FEATURE_NAMES + ["label"] if c not in df.columns]
    if missing:
        raise ValueError(f"Compiled CSV missing columns: {missing}")
    df = df[df["label"].isin(CLASSES)].copy()
    for col in FEATURE_NAMES:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=FEATURE_NAMES + ["label"])
    return df


def main() -> None:
    df = load_training_frame()
    print("Loaded", COMPILED_CSV)
    print("Class counts:\n", df["label"].value_counts().reindex(CLASSES))

    if "split" in df.columns and set(df["split"].dropna()) >= {"train", "test"}:
        train_df = df[df["split"] == "train"]
        test_df = df[df["split"] == "test"]
        # fold val into train for the final production fit, keep held-out test
        val_df = df[df["split"] == "val"]
        train_df = pd.concat([train_df, val_df], ignore_index=True)
        print(f"Using compiled splits: train+val={len(train_df)} test={len(test_df)}")
        X_train, y_train = train_df[FEATURE_NAMES], train_df["label"]
        X_test, y_test = test_df[FEATURE_NAMES], test_df["label"]
    else:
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

    out_dir = ROOT / "outputs"
    model_dir = ROOT / "models"
    out_dir.mkdir(exist_ok=True)
    model_dir.mkdir(exist_ok=True)
    df[FEATURE_NAMES + ["label"]].to_csv(out_dir / "fused_labelled_dataset.csv", index=False)

    bundle = {
        "model": rf,
        "scaler": scaler,
        "features": FEATURE_NAMES,
        "classes": CLASSES,
        "model_version": MODEL_VERSION,
        "trained_from": str(COMPILED_CSV),
        "labelled_rows": int(len(df)),
    }
    joblib.dump(bundle, model_dir / "rf_bundle.joblib")
    joblib.dump(rf, model_dir / "rf_tomato_spoilage.joblib")
    joblib.dump(scaler, model_dir / "minmax_scaler.joblib")
    joblib.dump(CLASSES, model_dir / "label_classes.joblib")
    joblib.dump(FEATURE_NAMES, model_dir / "feature_names.joblib")
    print("Saved:", model_dir / "rf_bundle.joblib")


if __name__ == "__main__":
    main()
