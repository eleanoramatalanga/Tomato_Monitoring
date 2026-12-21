"""Smoke-test the balanced fusion + Random Forest pipeline.

Uses the same four class ids as the dashboard / backend.
Does not overwrite the deployed rf_bundle.joblib artefacts.
"""
from pathlib import Path
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

warnings.filterwarnings("ignore")
RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
rng = np.random.default_rng(RANDOM_STATE)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "Dataset"
FRESHLAB_DIR = DATA_DIR / "FreshLab-Tomato_Dataset_v1.0" / "metadata"
OUT_DIR = Path(__file__).resolve().parent / "outputs"
SMOKE_DIR = OUT_DIR / "smoke"
SMOKE_DIR.mkdir(parents=True, exist_ok=True)

CLASSES = [
    "normal",
    "high_moisture_hazard",
    "fruit_decay",
    "mould_growth",
]
FEATURES = ["temperature", "humidity", "co2", "mq9", "mq135"]

ds1 = pd.read_csv(DATA_DIR / "environmental2025.csv")[["co2", "temperature", "humidity"]]
frames = []
for name in ["Tomato D1.csv", "Tomato D2.csv", "Tomato D3.csv", "Tomato D4.csv", "tomato D5.csv"]:
    tmp = pd.read_csv(DATA_DIR / name)[["MQ9", "MQ135"]].rename(columns={"MQ9": "mq9", "MQ135": "mq135"})
    frames.append(tmp)
ds2 = pd.concat(frames, ignore_index=True)

ds3_raw = pd.read_csv(FRESHLAB_DIR / "environmental_readings.csv")
STORAGE_TEMP_C = {"refrigerated": (4.0, 10.0), "ambient": (18.0, 26.0), "outdoor": (15.0, 35.0)}
ds3 = ds3_raw[["storage_condition", "relative_humidity_percent"]].rename(
    columns={"relative_humidity_percent": "humidity"}
)

def impute_temp(row):
    lo, hi = STORAGE_TEMP_C.get(row["storage_condition"], (18.0, 26.0))
    return float(rng.uniform(lo, hi))

ds3["temperature"] = ds3.apply(impute_temp, axis=1)
ds3 = ds3.dropna(subset=["humidity"])

mq9_q = ds2["mq9"].quantile([0.20, 0.40, 0.60, 0.70, 0.80]).to_dict()
mq135_q = ds2["mq135"].quantile([0.20, 0.40, 0.60, 0.70, 0.80]).to_dict()
mq9_min, mq9_max = float(ds2["mq9"].min()), float(ds2["mq9"].max())
mq135_min, mq135_max = float(ds2["mq135"].min()), float(ds2["mq135"].max())


def sample_from_pool(pool, n, filters, rng_seed):
    sub = pool.copy()
    for col, (lo, hi) in filters.items():
        if col in sub.columns:
            sub = sub[(sub[col] >= lo) & (sub[col] <= hi)]
    if len(sub) == 0:
        sub = pool
    return sub.sample(n=n, replace=True, random_state=rng_seed).reset_index(drop=True)


def blend_humidity(n, h_lo, h_hi, seed):
    a = ds1.sample(n=n, replace=True, random_state=seed).reset_index(drop=True)
    b = ds3.sample(n=n, replace=True, random_state=seed + 7).reset_index(drop=True)
    pick = rng.random(n) < 0.45
    h = np.where(pick, b["humidity"].to_numpy(), a["humidity"].to_numpy())
    h = np.clip(h, h_lo - 5, h_hi + 5)
    outside = (h < h_lo) | (h > h_hi)
    if outside.any():
        src = ds3["humidity"] if h_lo >= 85 else ds1["humidity"]
        cand = src[(src >= h_lo) & (src <= h_hi)]
        if len(cand) == 0:
            cand = pd.Series(rng.uniform(h_lo, h_hi, size=max(10, int(outside.sum()))))
        h[outside] = cand.sample(n=int(outside.sum()), replace=True, random_state=seed).to_numpy()
    return h


PER_CLASS = 1000
class_frames = []

clim = sample_from_pool(ds1, PER_CLASS, {"temperature": (10, 25), "humidity": (50, 80), "co2": (400, 650)}, 1)
gas = sample_from_pool(ds2, PER_CLASS, {"mq9": (mq9_min, mq9_q[0.40]), "mq135": (mq135_min, mq135_q[0.40])}, 2)
class_frames.append(pd.DataFrame({
    "temperature": clim["temperature"].to_numpy(),
    "humidity": blend_humidity(PER_CLASS, 50, 80, 3),
    "co2": clim["co2"].to_numpy(),
    "mq9": gas["mq9"].to_numpy(),
    "mq135": gas["mq135"].to_numpy(),
    "label": "normal",
}))

clim = sample_from_pool(ds1, PER_CLASS, {"temperature": (15, 28), "humidity": (70, 100), "co2": (400, 750)}, 11)
gas = sample_from_pool(ds2, PER_CLASS, {"mq9": (mq9_min, mq9_q[0.60]), "mq135": (mq135_min, mq135_q[0.60])}, 12)
class_frames.append(pd.DataFrame({
    "temperature": clim["temperature"].to_numpy(),
    "humidity": blend_humidity(PER_CLASS, 90, 99, 13),
    "co2": clim["co2"].to_numpy(),
    "mq9": gas["mq9"].to_numpy(),
    "mq135": gas["mq135"].to_numpy(),
    "label": "high_moisture_hazard",
}))

clim = sample_from_pool(ds1, PER_CLASS, {"temperature": (24, 32), "humidity": (70, 100), "co2": (700, 1800)}, 21)
gas = sample_from_pool(ds2, PER_CLASS, {"mq9": (mq9_q[0.60], mq9_max), "mq135": (mq135_q[0.60], mq135_max)}, 22)
class_frames.append(pd.DataFrame({
    "temperature": clim["temperature"].to_numpy(),
    "humidity": blend_humidity(PER_CLASS, 75, 92, 23),
    "co2": clim["co2"].to_numpy(),
    "mq9": gas["mq9"].to_numpy(),
    "mq135": gas["mq135"].to_numpy(),
    "label": "fruit_decay",
}))

clim = sample_from_pool(ds1, PER_CLASS, {"temperature": (20, 32), "humidity": (70, 100), "co2": (600, 1600)}, 31)
gas = sample_from_pool(ds2, PER_CLASS, {"mq9": (mq9_q[0.20], mq9_q[0.70]), "mq135": (mq135_q[0.60], mq135_max)}, 32)
class_frames.append(pd.DataFrame({
    "temperature": clim["temperature"].to_numpy(),
    "humidity": blend_humidity(PER_CLASS, 85, 98, 33),
    "co2": clim["co2"].to_numpy(),
    "mq9": gas["mq9"].to_numpy(),
    "mq135": gas["mq135"].to_numpy(),
    "label": "mould_growth",
}))

fused = pd.concat(class_frames, ignore_index=True).sample(frac=1.0, random_state=RANDOM_STATE)
print("Class counts:\n", fused["label"].value_counts())

df = fused.copy()
for col in FEATURES:
    lo, hi = df[col].quantile([0.01, 0.99])
    df[col] = df[col].clip(lo, hi)

df["temp_humidity_index"] = df["temperature"] * df["humidity"] / 100.0
df["gas_ratio"] = df["mq9"] / (df["mq135"] + 1e-6)
df["co2_humidity"] = df["co2"] * df["humidity"] / 1000.0
df["mq_sum"] = df["mq9"] + df["mq135"]
df["comfort_deviation"] = np.sqrt((df["temperature"] - 18.0) ** 2 + (df["humidity"] - 75.0) ** 2)

ALL_FEATURES = FEATURES + [
    "temp_humidity_index", "gas_ratio", "co2_humidity", "mq_sum", "comfort_deviation"
]
X, y = df[ALL_FEATURES], df["label"]
X_train, X_temp, y_train, y_temp = train_test_split(X, y, test_size=0.30, random_state=RANDOM_STATE, stratify=y)
X_val, X_test, y_val, y_test = train_test_split(X_temp, y_temp, test_size=0.50, random_state=RANDOM_STATE, stratify=y_temp)

scaler = MinMaxScaler()
X_train_s = scaler.fit_transform(X_train)
X_test_s = scaler.transform(X_test)

rf = RandomForestClassifier(
    n_estimators=150, max_depth=12, min_samples_leaf=2,
    class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1,
)
rf.fit(X_train_s, y_train)
pred = rf.predict(X_test_s)
print("Test accuracy:", round(accuracy_score(y_test, pred), 4))
print("Test macro-F1:", round(f1_score(y_test, pred, average="macro"), 4))
print(classification_report(y_test, pred, labels=CLASSES))

joblib.dump(rf, SMOKE_DIR / "rf_smoke.joblib")
joblib.dump(scaler, SMOKE_DIR / "minmax_scaler_smoke.joblib")
fused.to_csv(SMOKE_DIR / "fused_labelled_dataset_smoke.csv", index=False)
print("Smoke artefacts written under", SMOKE_DIR)
print("Smoke test OK")
