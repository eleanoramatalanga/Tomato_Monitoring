"""
Retrain the Random Forest from a labelled collection CSV.

Only rows with a human `label` are used. Predicted classes are ignored.
Valid labels: normal, high_moisture_hazard, fruit_decay, mould_growth.

Usage:
  python ml/train_from_csv.py
  python ml/train_from_csv.py --csv backend/data/collected/dataset.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

RANDOM_STATE = 42
ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
DEFAULT_CSV = PROJECT / "backend" / "data" / "collected" / "dataset.csv"

CLASSES = ["normal", "high_moisture_hazard", "fruit_decay", "mould_growth"]
FEATURE_NAMES = [
    "temperature_c",
    "humidity_rh",
    "mq135_raw",
    "mq9_raw",
    "object_temp_c",
    "mlx_ambient_c",
    "object_minus_ambient_c",
]
MIN_PER_CLASS = 10


def load_labelled(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        raise FileNotFoundError(f"Collection CSV not found: {csv_path}")
    df = pd.read_csv(csv_path)
    if "object_minus_ambient_c" not in df.columns and {"object_temp_c", "mlx_ambient_c"} <= set(df.columns):
        df["object_minus_ambient_c"] = df["object_temp_c"] - df["mlx_ambient_c"]
    missing = [c for c in FEATURE_NAMES + ["label"] if c not in df.columns]
    if missing:
        raise ValueError(f"CSV missing columns: {missing}")
    labelled = df[df["label"].astype(str).str.strip().isin(CLASSES)].copy()
    labelled["label"] = labelled["label"].astype(str).str.strip()
    for col in FEATURE_NAMES:
        labelled[col] = pd.to_numeric(labelled[col], errors="coerce")
    labelled = labelled.dropna(subset=FEATURE_NAMES + ["label"])
    return labelled


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    ap.add_argument("--min-per-class", type=int, default=MIN_PER_CLASS)
    args = ap.parse_args()

    labelled = load_labelled(args.csv)
    print("Labelled rows:", len(labelled))
    print(labelled["label"].value_counts())

    counts = labelled["label"].value_counts()
    missing = [c for c in CLASSES if counts.get(c, 0) < args.min_per_class]
    if missing:
        raise SystemExit(
            "Retrain refused. Each class needs at least "
            f"{args.min_per_class} labelled rows. Missing or short: {missing}. "
            "Fill the `label` column in Excel with the four class ids, then retry."
        )

    X = labelled[FEATURE_NAMES]
    y = labelled["label"]
    stratify = y if y.nunique() > 1 and y.value_counts().min() >= 2 else None
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=stratify
    )

    scaler = MinMaxScaler()
    X_train_s = scaler.fit_transform(X_train)
    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    rf.fit(X_train_s, y_train)
    pred = rf.predict(scaler.transform(X_test))
    print(classification_report(y_test, pred, labels=CLASSES, zero_division=0))

    model_dir = ROOT / "models"
    model_dir.mkdir(exist_ok=True)
    bundle = {
        "model": rf,
        "scaler": scaler,
        "features": FEATURE_NAMES,
        "classes": CLASSES,
        "model_version": "rf-tomato-collected",
        "trained_from": str(args.csv),
        "labelled_rows": int(len(labelled)),
    }
    joblib.dump(bundle, model_dir / "rf_bundle.joblib")
    joblib.dump(rf, model_dir / "rf_tomato_spoilage.joblib")
    joblib.dump(scaler, model_dir / "minmax_scaler.joblib")
    joblib.dump(CLASSES, model_dir / "label_classes.joblib")
    joblib.dump(FEATURE_NAMES, model_dir / "feature_names.joblib")
    out_dir = ROOT / "outputs"
    out_dir.mkdir(exist_ok=True)
    labelled.to_csv(out_dir / "labelled_training_used.csv", index=False)
    print("Saved", model_dir / "rf_bundle.joblib")


if __name__ == "__main__":
    main()
