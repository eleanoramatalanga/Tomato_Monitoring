"""
Compile project features from the Final Year Project Dataset folder.

Keeps only parameters the TomatoGuard model / dashboard contract needs:
  temperature_c, humidity_rh, mq135_raw, mq9_raw,
  object_temp_c, mlx_ambient_c, object_minus_ambient_c, label

Sources used (others in Dataset/ are ignored):
  - sample_sensor_data.csv          (labelled project samples)
  - environmental2025.csv           (temperature, humidity; co2 available but not a model feature)
  - Tomato D1..D5.csv               (MQ9, MQ135 ADC-like counts)
  - leaf_temperature2025.csv        (object / surface temperature pool)
  - FreshLab environmental_readings (humidity for tomato-store conditions)

Writes:
  ml/outputs/project_training_dataset.csv
  backend/data/project_dataset.csv
  public/project_dataset.csv
  src/data/dataset/project_readings.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

RANDOM_STATE = 42
PER_CLASS_FUSED = 1500

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
DATA = Path(r"C:\Users\HP\Downloads\Final Year Project\Dataset")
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

SAMPLE_LABEL_MAP = {
    "Normal": "normal",
    "High Moisture": "high_moisture_hazard",
    "Fruit Decay": "fruit_decay",
    "Mould": "mould_growth",
    "Mold": "mould_growth",
}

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
    raise FileNotFoundError(f"Dataset folder not found.\nTried:\n  {DATA}\n  {ALT_DATA}")


def sample_in_window(series: pd.Series, lo: float, hi: float, n: int, rng: np.random.Generator) -> np.ndarray:
    cand = series[(series >= lo) & (series <= hi)].dropna()
    if len(cand) < max(20, n // 50):
        base = series.dropna().sample(n=n, replace=True, random_state=int(rng.integers(0, 1_000_000))).to_numpy(dtype=float)
        base = np.clip(base, lo - (hi - lo) * 0.2, hi + (hi - lo) * 0.2)
        mask = (base < lo) | (base > hi)
        base[mask] = rng.uniform(lo, hi, size=int(mask.sum()))
        return base
    return cand.sample(n=n, replace=True, random_state=int(rng.integers(0, 1_000_000))).to_numpy(dtype=float)


def load_sample_sensor(d: Path) -> pd.DataFrame:
    """Map the project sample_sensor_data.csv onto the contract feature names."""
    path = d / "sample_sensor_data.csv"
    if not path.exists():
        return pd.DataFrame(columns=FEATURE_NAMES + ["label", "source"])
    raw = pd.read_csv(path)
    mq_scale = 4095.0  # sample file stores normalised 0..1 gas signals
    object_temp = raw["thermal_max"].astype(float)
    ambient = raw["thermal_avg"].astype(float)
    df = pd.DataFrame(
        {
            "temperature_c": raw["temperature"].astype(float).round(2),
            "humidity_rh": raw["humidity"].astype(float).round(2),
            "mq135_raw": (raw["mq135"].astype(float) * mq_scale).clip(0, 4095).round().astype(int),
            "mq9_raw": (raw["mq9"].astype(float) * mq_scale).clip(0, 4095).round().astype(int),
            "object_temp_c": object_temp.round(2),
            "mlx_ambient_c": ambient.round(2),
            "object_minus_ambient_c": (object_temp - ambient).round(2),
            "label": raw["label"].map(SAMPLE_LABEL_MAP),
            "source": "sample_sensor_data",
            "timestamp": pd.to_datetime(raw["timestamp"], errors="coerce").dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    )
    return df[df["label"].isin(CLASSES)].reset_index(drop=True)


def load_climate(d: Path, rng: np.random.Generator) -> pd.DataFrame:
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


def load_gas(d: Path) -> pd.DataFrame:
    frames = []
    for name in ["Tomato D1.csv", "Tomato D2.csv", "Tomato D3.csv", "Tomato D4.csv", "tomato D5.csv"]:
        path = d / name
        if path.exists():
            tmp = pd.read_csv(path)[["MQ9", "MQ135"]].rename(columns={"MQ9": "mq9_raw", "MQ135": "mq135_raw"})
            frames.append(tmp)
    if not frames:
        raise FileNotFoundError("No Tomato D*.csv gas files found")
    gas = pd.concat(frames, ignore_index=True).dropna()
    # Tomato D files are small-range ADC-like counts; stretch into the ESP32 12-bit window
    # while keeping relative ordering from the real recordings.
    for col in ("mq9_raw", "mq135_raw"):
        lo, hi = gas[col].quantile(0.01), gas[col].quantile(0.99)
        scaled = (gas[col] - lo) / max(hi - lo, 1e-6)
        gas[col] = (scaled.clip(0, 1) * 4095).round().astype(int)
    return gas


def load_leaf(d: Path) -> pd.Series:
    path = d / "leaf_temperature2025.csv"
    if not path.exists():
        return pd.Series(dtype=float)
    leaf = pd.read_csv(path)["leaf_temperature"].dropna()
    return leaf[(leaf > 0) & (leaf < 45)]


def build_fused(climate: pd.DataFrame, gas: pd.DataFrame, leaf: pd.Series, rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    for cls in CLASSES:
        w = CLASS_WINDOWS[cls]
        n = PER_CLASS_FUSED
        t = sample_in_window(climate["temperature_c"], *w["temperature_c"], n, rng)
        h = sample_in_window(climate["humidity_rh"], *w["humidity_rh"], n, rng)
        mq135 = sample_in_window(gas["mq135_raw"].astype(float), *w["mq135_raw"], n, rng).round().astype(int)
        mq9 = sample_in_window(gas["mq9_raw"].astype(float), *w["mq9_raw"], n, rng).round().astype(int)
        delta = rng.uniform(*w["object_delta"], size=n)
        if len(leaf) > 50:
            obj = sample_in_window(leaf, float(np.min(t) - 1), float(np.max(t) + 3), n, rng)
            # Pull object temps toward air temp + class delta so MLX-style features stay coherent
            obj = 0.5 * obj + 0.5 * (t + delta)
        else:
            obj = t + delta
        ambient = t + rng.uniform(0.1, 0.5, size=n)
        rows.append(
            pd.DataFrame(
                {
                    "temperature_c": np.round(t, 2),
                    "humidity_rh": np.round(np.clip(h, 0, 100), 2),
                    "mq135_raw": np.clip(mq135, 0, 4095),
                    "mq9_raw": np.clip(mq9, 0, 4095),
                    "object_temp_c": np.round(obj, 2),
                    "mlx_ambient_c": np.round(ambient, 2),
                    "object_minus_ambient_c": np.round(obj - ambient, 2),
                    "label": cls,
                    "source": "fused_env_mq_leaf",
                    "timestamp": pd.NaT,
                }
            )
        )
    return pd.concat(rows, ignore_index=True)


def assign_splits(df: pd.DataFrame) -> pd.DataFrame:
    train_idx, temp_idx = train_test_split(
        df.index, test_size=0.30, random_state=RANDOM_STATE, stratify=df["label"]
    )
    temp = df.loc[temp_idx]
    val_idx, test_idx = train_test_split(
        temp.index, test_size=0.50, random_state=RANDOM_STATE, stratify=temp["label"]
    )
    split = pd.Series("train", index=df.index)
    split.loc[val_idx] = "val"
    split.loc[test_idx] = "test"
    out = df.copy()
    out["split"] = split
    return out


def rows_to_dashboard_json(df: pd.DataFrame, per_class: int = 120) -> list[dict]:
    """Compact labelled readings for the dashboard dataset mode."""
    parts = []
    for cls in CLASSES:
        chunk = df[df["label"] == cls].head(per_class)
        parts.append(chunk)
    slim = pd.concat(parts, ignore_index=True)
    records = []
    for i, row in slim.iterrows():
        ts = row.get("timestamp")
        if not isinstance(ts, str) or not ts:
            ts = f"2026-01-01T{i % 24:02d}:{(i * 3) % 60:02d}:00Z"
        records.append(
            {
                "timestamp": ts,
                "unit_id": "unitA",
                "device_id": "dataset-compiled",
                "seq": int(i) + 1,
                "temperature_c": float(row["temperature_c"]),
                "humidity_rh": float(row["humidity_rh"]),
                "mq135_raw": int(row["mq135_raw"]),
                "mq9_raw": int(row["mq9_raw"]),
                "object_temp_c": float(row["object_temp_c"]),
                "mlx_ambient_c": float(row["mlx_ambient_c"]),
                "object_minus_ambient_c": float(row["object_minus_ambient_c"]),
                "label": row["label"],
                "split": row.get("split", "train"),
                "source": row.get("source", "compiled"),
            }
        )
    return records


def main() -> None:
    rng = np.random.default_rng(RANDOM_STATE)
    d = data_dir()
    print("Dataset folder:", d)

    sample = load_sample_sensor(d)
    print("sample_sensor_data rows:", len(sample))
    climate = load_climate(d, rng)
    gas = load_gas(d)
    leaf = load_leaf(d)
    print("climate rows:", len(climate), "gas rows:", len(gas), "leaf rows:", len(leaf))

    fused = build_fused(climate, gas, leaf, rng)
    print("fused rows:", len(fused))

    df = pd.concat([sample, fused], ignore_index=True)
    df = df.sample(frac=1.0, random_state=RANDOM_STATE).reset_index(drop=True)
    df = assign_splits(df)

    cols = FEATURE_NAMES + ["label", "split", "source", "timestamp"]
    df = df[cols]

    out_dir = ROOT / "outputs"
    out_dir.mkdir(exist_ok=True)
    csv_path = out_dir / "project_training_dataset.csv"
    df.to_csv(csv_path, index=False)

    backend_csv = PROJECT / "backend" / "data" / "project_dataset.csv"
    backend_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(backend_csv, index=False)

    public_dir = PROJECT / "public"
    public_dir.mkdir(exist_ok=True)
    df.to_csv(public_dir / "project_dataset.csv", index=False)

    dash_dir = PROJECT / "src" / "data" / "dataset"
    dash_dir.mkdir(parents=True, exist_ok=True)
    readings = rows_to_dashboard_json(df)
    (dash_dir / "project_readings.json").write_text(json.dumps(readings, indent=2), encoding="utf-8")

    print("\nClass counts:")
    print(df["label"].value_counts().reindex(CLASSES).to_string())
    print("\nSplit counts:")
    print(pd.crosstab(df["split"], df["label"]).reindex(index=["train", "val", "test"], columns=CLASSES).to_string())
    print("\nWrote:")
    print(" ", csv_path)
    print(" ", backend_csv)
    print(" ", public_dir / "project_dataset.csv")
    print(" ", dash_dir / "project_readings.json", f"({len(readings)} dashboard rows)")


if __name__ == "__main__":
    main()
