"""Generate tomato_spoilage_random_forest.ipynb"""
import json
from pathlib import Path

nb_path = Path(__file__).with_name("tomato_spoilage_random_forest.ipynb")


def md(source: str):
    lines = source.strip("\n").split("\n")
    src = [line + "\n" for line in lines]
    if src:
        src[-1] = src[-1].rstrip("\n")
    return {"cell_type": "markdown", "metadata": {}, "source": src}


def code(source: str):
    lines = source.strip("\n").split("\n")
    src = [line + "\n" for line in lines]
    if src:
        src[-1] = src[-1].rstrip("\n")
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": src,
    }


cells = []

cells.append(md("""
# Tomato Post-Harvest Spoilage Classification with Random Forest

**Project:** Intelligent Post-Harvest Spoilage Monitoring and Detection System  
**Hardware context:** ESP32 + DHT22 + MQ-9 + MQ-135 + OLED  
**Model:** Random Forest Classifier  

### Target classes (same ids as the dashboard / backend)
| id | Label | Meaning |
|----|-------|---------|
| `normal` | Normal | Safe storage conditions |
| `high_moisture_hazard` | High Moisture Hazard | Excess humidity / condensation risk |
| `fruit_decay` | Fruit Decay | Soft rotting / decay conditions |
| `mould_growth` | Mould Growth | Conditions favouring fungal spoilage |

### Notebook pipeline
1. Setup and paths  
2. Collect columns from three datasets  
3. Explore raw extracted data  
4. Fuse datasets into one feature table  
5. Rule-based labelling from tomato storage conditions  
6. Preprocessing (missing values, outliers, cleaning)  
7. Normalisation (Min-Max)  
8. Feature engineering graphs + feature extraction  
9. Train / validation / test split (70 / 15 / 15)  
10. Random Forest training and tuning  
11. Evaluation and export for ESP32 deployment
"""))

cells.append(md("""
## 1. Setup — imports, paths, and constants
"""))

cells.append(code("""
import warnings
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    f1_score,
)
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedKFold,
    cross_val_score,
    train_test_split,
)
from sklearn.preprocessing import LabelEncoder, MinMaxScaler

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", context="notebook")
RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)

# Root of the Final Year Project folder (parent of this ml/ directory)
PROJECT_ROOT = Path("..").resolve()
DATA_DIR = PROJECT_ROOT / "Dataset"
FRESHLAB_DIR = DATA_DIR / "FreshLab-Tomato_Dataset_v1.0" / "metadata"
OUT_DIR = Path("outputs")
MODEL_DIR = Path("models")
OUT_DIR.mkdir(exist_ok=True)
MODEL_DIR.mkdir(exist_ok=True)

CLASSES = [
    "normal",
    "high_moisture_hazard",
    "fruit_decay",
    "mould_growth",
]
CLASS_LABELS = {
    "normal": "Normal",
    "high_moisture_hazard": "High Moisture Hazard",
    "fruit_decay": "Fruit Decay",
    "mould_growth": "Mould Growth",
}

FEATURES = ["temperature", "humidity", "co2", "mq9", "mq135"]

print("PROJECT_ROOT:", PROJECT_ROOT)
print("DATA_DIR exists:", DATA_DIR.exists())
print("FRESHLAB_DIR exists:", FRESHLAB_DIR.exists())
"""))

cells.append(md("""
## 2. Data collection — extract only the needed columns

We use **three separate datasets**, each contributing the sensor channels that match our ESP32 rig:

| # | Dataset | Columns kept | Role in the model |
|---|---------|--------------|-------------------|
| 1 | `environmental2025.csv` | `co2`, `temperature`, `humidity` | Ambient climate + CO2 (air quality proxy) |
| 2 | `Tomato D1.csv` ... `tomato D5.csv` | `MQ9`, `MQ135` | Gas signatures (spoilage VOCs / combustibles) |
| 3 | FreshLab `environmental_readings.csv` | `temperature_c`, `relative_humidity_percent` | Tomato-storage climate reference |

> These sources were collected at different times and are **not row-aligned**.  
> Section 4 fuses them into one supervised learning table; Section 5 assigns class labels from tomato storage science.
"""))

cells.append(md("""
### 2.1 Dataset 1 — CO2, temperature, humidity
"""))

cells.append(code("""
ds1_raw = pd.read_csv(DATA_DIR / "environmental2025.csv")
print("Dataset 1 raw shape:", ds1_raw.shape)
print("Columns:", list(ds1_raw.columns))
ds1_raw.head()
"""))

cells.append(code("""
ds1 = ds1_raw[["co2", "temperature", "humidity"]].copy()
ds1["source"] = "environmental2025"
print("Dataset 1 extracted:", ds1.shape)
print(ds1.describe().round(2))
ds1.head()
"""))

cells.append(md("""
### 2.2 Dataset 2 — MQ-9 and MQ-135 (Tomato D1-D5)
"""))

cells.append(code("""
tomato_files = [
    "Tomato D1.csv",
    "Tomato D2.csv",
    "Tomato D3.csv",
    "Tomato D4.csv",
    "tomato D5.csv",
]

frames = []
for name in tomato_files:
    path = DATA_DIR / name
    tmp = pd.read_csv(path)
    tmp = tmp[["MQ9", "MQ135"]].copy()
    tmp = tmp.rename(columns={"MQ9": "mq9", "MQ135": "mq135"})
    tmp["file"] = name
    frames.append(tmp)
    print(
        f"{name:20s} rows={len(tmp):6d}  "
        f"MQ9[{tmp.mq9.min():.0f}-{tmp.mq9.max():.0f}]  "
        f"MQ135[{tmp.mq135.min():.0f}-{tmp.mq135.max():.0f}]"
    )

ds2 = pd.concat(frames, ignore_index=True)
ds2["source"] = "tomato_gas"
print("\\nDataset 2 extracted:", ds2.shape)
print(ds2[["mq9", "mq135"]].describe().round(2))
ds2.head()
"""))

cells.append(md("""
### 2.3 Dataset 3 — temperature and humidity (FreshLab tomato storage)
"""))

cells.append(code("""
ds3_raw = pd.read_csv(FRESHLAB_DIR / "environmental_readings.csv")
print("Dataset 3 raw shape:", ds3_raw.shape)
print("Columns:", list(ds3_raw.columns))
print("\\nNull counts:")
print(ds3_raw[["temperature_c", "relative_humidity_percent"]].isna().sum())
print("\\nStorage conditions:")
print(ds3_raw["storage_condition"].value_counts())
ds3_raw.head()
"""))

cells.append(code("""
# FreshLab temperature_c is fully missing in this release.
# Keep humidity from FreshLab and impute temperature from typical
# tomato-storage ranges for each storage_condition (documented below).
STORAGE_TEMP_C = {
    "refrigerated": (4.0, 10.0),   # cold-chain tomato storage
    "ambient": (18.0, 26.0),       # room / shade store
    "outdoor": (15.0, 35.0),       # exposed / field-adjacent
}

ds3 = ds3_raw[["storage_condition", "day", "relative_humidity_percent"]].copy()
ds3 = ds3.rename(columns={"relative_humidity_percent": "humidity"})

rng = np.random.default_rng(RANDOM_STATE)


def impute_temp(row):
    lo, hi = STORAGE_TEMP_C.get(row["storage_condition"], (18.0, 26.0))
    return float(rng.uniform(lo, hi))


ds3["temperature"] = ds3.apply(impute_temp, axis=1)
ds3 = ds3[["temperature", "humidity", "storage_condition", "day"]].dropna(subset=["humidity"])
ds3["source"] = "freshlab_env"
print("Dataset 3 extracted:", ds3.shape)
print(ds3.describe().round(2))
ds3.head()
"""))

cells.append(md("""
## 3. Exploratory look at the extracted columns
"""))

cells.append(code("""
fig, axes = plt.subplots(2, 3, figsize=(14, 8))

sns.histplot(ds1["temperature"], kde=True, ax=axes[0, 0], color="steelblue")
axes[0, 0].set_title("DS1 — Temperature (C)")

sns.histplot(ds1["humidity"], kde=True, ax=axes[0, 1], color="teal")
axes[0, 1].set_title("DS1 — Humidity (%RH)")

sns.histplot(ds1["co2"], kde=True, ax=axes[0, 2], color="darkorange")
axes[0, 2].set_title("DS1 — CO2 (ppm)")

sns.histplot(ds2["mq9"], kde=True, ax=axes[1, 0], color="crimson")
axes[1, 0].set_title("DS2 — MQ-9 (ADC)")

sns.histplot(ds2["mq135"], kde=True, ax=axes[1, 1], color="purple")
axes[1, 1].set_title("DS2 — MQ-135 (ADC)")

sns.histplot(ds3["humidity"], kde=True, ax=axes[1, 2], color="seagreen")
axes[1, 2].set_title("DS3 — FreshLab Humidity (%RH)")

plt.tight_layout()
plt.savefig(OUT_DIR / "01_raw_feature_distributions.png", dpi=150, bbox_inches="tight")
plt.show()
"""))

cells.append(md("""
## 4-5. Dataset fusion + condition-based labelling

The three sources are asynchronous, so we **do not** join them by timestamp.  
Instead we build a balanced supervised table by sampling real values from each dataset
**inside tomato-condition windows** for the four target classes.

### Condition windows (tomato storage science)

| Class | Temperature | Humidity | CO2 | MQ-9 | MQ-135 |
|-------|-------------|----------|-----|------|--------|
| **Normal** (`normal`) | 10-25 C | 50-80 %RH | low-moderate | low | low |
| **High Moisture Hazard** (`high_moisture_hazard`) | 15-28 C | 90-99 %RH | moderate | low-moderate | low-moderate |
| **Fruit Decay** (`fruit_decay`) | 24-32 C | 75-92 %RH | elevated | high | high |
| **Mould Growth** (`mould_growth`) | 20-32 C | 85-98 %RH | elevated | moderate | high |

All numeric values still come from your three datasets (Dataset 1 climate/CO2, Dataset 2 gases, Dataset 3 tomato-store humidity).
"""))

cells.append(code("""
# Empirical MQ ranges from Dataset 2 (used to pick low/high gas cohorts)
mq9_q = ds2["mq9"].quantile([0.20, 0.40, 0.60, 0.70, 0.80]).to_dict()
mq135_q = ds2["mq135"].quantile([0.20, 0.40, 0.60, 0.70, 0.80]).to_dict()
print("MQ-9 quantiles:", {round(k, 2): round(v, 1) for k, v in mq9_q.items()})
print("MQ-135 quantiles:", {round(k, 2): round(v, 1) for k, v in mq135_q.items()})

mq9_min, mq9_max = float(ds2["mq9"].min()), float(ds2["mq9"].max())
mq135_min, mq135_max = float(ds2["mq135"].min()), float(ds2["mq135"].max())


def sample_from_pool(pool: pd.DataFrame, n: int, filters: dict, rng_seed: int):
    \"\"\"Sample n rows from pool after applying inclusive min/max filters per column.\"\"\"
    sub = pool.copy()
    for col, (lo, hi) in filters.items():
        if col in sub.columns:
            sub = sub[(sub[col] >= lo) & (sub[col] <= hi)]
    if len(sub) == 0:
        sub = pool  # fallback if a window is too tight
    return sub.sample(n=n, replace=True, random_state=rng_seed).reset_index(drop=True)


def blend_humidity(n, h_lo, h_hi, seed):
    \"\"\"Mix Dataset 1 + FreshLab humidity, then clip into the class humidity window.\"\"\"
    a = ds1.sample(n=n, replace=True, random_state=seed).reset_index(drop=True)
    b = ds3.sample(n=n, replace=True, random_state=seed + 7).reset_index(drop=True)
    pick = rng.random(n) < 0.45
    h = np.where(pick, b["humidity"].to_numpy(), a["humidity"].to_numpy())
    # Softly pull values into the target window while keeping real magnitude noise
    h = np.clip(h, h_lo - 5, h_hi + 5)
    # Re-draw any values still outside the class window from the window itself
    outside = (h < h_lo) | (h > h_hi)
    if outside.any():
        # use FreshLab high/low humidity samples when possible
        src = ds3["humidity"] if h_lo >= 85 else ds1["humidity"]
        cand = src[(src >= h_lo) & (src <= h_hi)]
        if len(cand) == 0:
            cand = pd.Series(rng.uniform(h_lo, h_hi, size=max(10, outside.sum())))
        h[outside] = cand.sample(n=int(outside.sum()), replace=True, random_state=seed).to_numpy()
    return h


PER_CLASS = 2000  # balanced classes -> 8000 rows total
class_frames = []

# --- Normal ---
n = PER_CLASS
clim = sample_from_pool(
    ds1, n,
    {"temperature": (10, 25), "humidity": (50, 80), "co2": (400, 650)},
    RANDOM_STATE,
)
gas = sample_from_pool(
    ds2, n,
    {"mq9": (mq9_min, mq9_q[0.40]), "mq135": (mq135_min, mq135_q[0.40])},
    RANDOM_STATE + 1,
)
hum = blend_humidity(n, 50, 80, RANDOM_STATE + 2)
normal = pd.DataFrame({
    "temperature": clim["temperature"].to_numpy(),
    "humidity": hum,
    "co2": clim["co2"].to_numpy(),
    "mq9": gas["mq9"].to_numpy(),
    "mq135": gas["mq135"].to_numpy(),
    "label": "normal",
})
class_frames.append(normal)

# --- High Moisture Hazard ---
clim = sample_from_pool(
    ds1, n,
    {"temperature": (15, 28), "humidity": (70, 100), "co2": (400, 750)},
    RANDOM_STATE + 10,
)
gas = sample_from_pool(
    ds2, n,
    {"mq9": (mq9_min, mq9_q[0.60]), "mq135": (mq135_min, mq135_q[0.60])},
    RANDOM_STATE + 11,
)
hum = blend_humidity(n, 90, 99, RANDOM_STATE + 12)
high_m = pd.DataFrame({
    "temperature": clim["temperature"].to_numpy(),
    "humidity": hum,
    "co2": clim["co2"].to_numpy(),
    "mq9": gas["mq9"].to_numpy(),
    "mq135": gas["mq135"].to_numpy(),
    "label": "high_moisture_hazard",
})
class_frames.append(high_m)

# --- Fruit Decay ---
clim = sample_from_pool(
    ds1, n,
    {"temperature": (24, 32), "humidity": (70, 100), "co2": (700, 1800)},
    RANDOM_STATE + 20,
)
gas = sample_from_pool(
    ds2, n,
    {"mq9": (mq9_q[0.60], mq9_max), "mq135": (mq135_q[0.60], mq135_max)},
    RANDOM_STATE + 21,
)
hum = blend_humidity(n, 75, 92, RANDOM_STATE + 22)
fruit = pd.DataFrame({
    "temperature": clim["temperature"].to_numpy(),
    "humidity": hum,
    "co2": clim["co2"].to_numpy(),
    "mq9": gas["mq9"].to_numpy(),
    "mq135": gas["mq135"].to_numpy(),
    "label": "fruit_decay",
})
class_frames.append(fruit)

# --- Mould Growth ---
clim = sample_from_pool(
    ds1, n,
    {"temperature": (20, 32), "humidity": (70, 100), "co2": (600, 1600)},
    RANDOM_STATE + 30,
)
gas = sample_from_pool(
    ds2, n,
    {"mq9": (mq9_q[0.20], mq9_q[0.70]), "mq135": (mq135_q[0.60], mq135_max)},
    RANDOM_STATE + 31,
)
hum = blend_humidity(n, 85, 98, RANDOM_STATE + 32)
mould = pd.DataFrame({
    "temperature": clim["temperature"].to_numpy(),
    "humidity": hum,
    "co2": clim["co2"].to_numpy(),
    "mq9": gas["mq9"].to_numpy(),
    "mq135": gas["mq135"].to_numpy(),
    "label": "mould_growth",
})
class_frames.append(mould)

fused = pd.concat(class_frames, ignore_index=True)
fused = fused.sample(frac=1.0, random_state=RANDOM_STATE).reset_index(drop=True)

print("Fused labelled table:", fused.shape)
print("\\nClass distribution:")
print(fused["label"].value_counts())
print("\\nFeature summary:")
print(fused[FEATURES].describe().round(2))

fused.to_csv(OUT_DIR / "fused_labelled_dataset.csv", index=False)
print("\\nSaved:", OUT_DIR / "fused_labelled_dataset.csv")
fused.head()
"""))

cells.append(code("""
fig, ax = plt.subplots(figsize=(8, 4))
order = CLASSES
counts = fused["label"].value_counts().reindex(order)
sns.barplot(x=counts.index, y=counts.values, ax=ax, palette="Set2")
ax.set_title("Label distribution after rule-based assignment")
ax.set_ylabel("Count")
ax.set_xlabel("Class")
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(OUT_DIR / "02_label_distribution.png", dpi=150, bbox_inches="tight")
plt.show()
"""))

cells.append(md("""
## 6. Data preprocessing

Steps (aligned with the proposal methodology):
1. Check missing values  
2. Remove physically impossible readings  
3. Cap extreme outliers (1st-99th percentile per feature)  
4. Keep only the model feature columns + label
"""))

cells.append(code("""
df = fused.copy()
print("Missing values before cleaning:")
print(df.isna().sum())

# Physical validity filters for tomato storage / sensor ranges
valid = (
    df["temperature"].between(-5, 50)
    & df["humidity"].between(0, 100)
    & df["co2"].between(300, 5000)
    & df["mq9"].gt(0)
    & df["mq135"].gt(0)
)
print(f"\\nRows before physical filter: {len(df)}")
df = df.loc[valid].copy()
print(f"Rows after physical filter:  {len(df)}")

# Percentile outlier capping (keeps extremes soft rather than deleting)
for col in FEATURES:
    lo, hi = df[col].quantile([0.01, 0.99])
    df[col] = df[col].clip(lo, hi)

print("\\nCleaned feature summary:")
print(df[FEATURES].describe().round(2))
print("\\nLabels after cleaning:")
print(df["label"].value_counts())
"""))

cells.append(md("""
## 7. Data normalisation (Min-Max)

Proposal formula:

$$
X_{norm} = \\frac{X - X_{min}}{X_{max} - X_{min}}
$$

We fit the scaler on the **training** split only (Section 9) to avoid leakage.  
Here we first inspect the raw feature scales, then define the scaler object.
"""))

cells.append(code("""
print("Raw feature scales (before Min-Max):")
scale_table = pd.DataFrame({
    "min": df[FEATURES].min(),
    "max": df[FEATURES].max(),
    "mean": df[FEATURES].mean(),
    "std": df[FEATURES].std(),
}).round(3)
display(scale_table)

scaler = MinMaxScaler()  # fitted later on X_train only
label_encoder = LabelEncoder()
label_encoder.fit(CLASSES)  # fixed class order
print("Label classes:", list(label_encoder.classes_))
"""))

cells.append(md("""
## 8. Feature engineering — graphs and feature extraction

### 8.1 Why these features?
Your ESP32 already produces the five primary channels. We add **derived features** that help Random Forest separate the four classes:

| Derived feature | Formula idea | Why it helps |
|-----------------|--------------|--------------|
| `temp_humidity_index` | `temperature * humidity / 100` | Combined heat-moisture stress |
| `gas_ratio` | `mq9 / mq135` | Relative MQ-9 vs MQ-135 response |
| `co2_humidity` | `co2 * humidity / 1000` | Respiration / decay under moisture |
| `mq_sum` | `mq9 + mq135` | Overall VOC / gas load |
| `comfort_deviation` | distance from ideal 18 C, 75 %RH | How far from safe tomato store |
"""))

cells.append(code("""
def extract_features(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    out["temp_humidity_index"] = out["temperature"] * out["humidity"] / 100.0
    out["gas_ratio"] = out["mq9"] / (out["mq135"] + 1e-6)
    out["co2_humidity"] = out["co2"] * out["humidity"] / 1000.0
    out["mq_sum"] = out["mq9"] + out["mq135"]
    out["comfort_deviation"] = np.sqrt(
        (out["temperature"] - 18.0) ** 2 + (out["humidity"] - 75.0) ** 2
    )
    return out


df_fe = extract_features(df)
ENGINEERED = [
    "temp_humidity_index",
    "gas_ratio",
    "co2_humidity",
    "mq_sum",
    "comfort_deviation",
]
ALL_FEATURES = FEATURES + ENGINEERED
print("All model features:")
for f in ALL_FEATURES:
    print(" -", f)
df_fe[ALL_FEATURES + ["label"]].head()
"""))

cells.append(md("""
### 8.2 Feature engineering graphs
"""))

cells.append(code("""
# Pairwise relationships for the primary sensors coloured by class
plot_cols = ["temperature", "humidity", "co2", "mq9", "mq135", "label"]
sample_plot = df_fe[plot_cols].sample(n=min(1500, len(df_fe)), random_state=RANDOM_STATE)

g = sns.pairplot(
    sample_plot,
    hue="label",
    hue_order=CLASSES,
    corner=True,
    plot_kws={"alpha": 0.45, "s": 18},
    diag_kind="kde",
)
g.fig.suptitle("Primary sensor relationships by class", y=1.02)
g.savefig(OUT_DIR / "03_pairplot_primary_features.png", dpi=120, bbox_inches="tight")
plt.show()
"""))

cells.append(code("""
fig, axes = plt.subplots(2, 3, figsize=(14, 8))
axes = axes.ravel()

for i, col in enumerate(FEATURES):
    sns.boxplot(data=df_fe, x="label", y=col, order=CLASSES, ax=axes[i], palette="Set2")
    axes[i].set_title(col)
    axes[i].tick_params(axis="x", rotation=20)

axes[-1].axis("off")
plt.tight_layout()
plt.savefig(OUT_DIR / "04_boxplots_by_class.png", dpi=150, bbox_inches="tight")
plt.show()
"""))

cells.append(code("""
fig, axes = plt.subplots(1, 3, figsize=(14, 4))
for ax, col in zip(axes, ["temp_humidity_index", "gas_ratio", "comfort_deviation"]):
    sns.violinplot(data=df_fe, x="label", y=col, order=CLASSES, ax=ax, palette="Pastel1")
    ax.set_title(col)
    ax.tick_params(axis="x", rotation=20)
plt.tight_layout()
plt.savefig(OUT_DIR / "05_engineered_feature_violins.png", dpi=150, bbox_inches="tight")
plt.show()
"""))

cells.append(code("""
corr = df_fe[ALL_FEATURES].corr()
plt.figure(figsize=(10, 8))
sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, square=True)
plt.title("Feature correlation heatmap")
plt.tight_layout()
plt.savefig(OUT_DIR / "06_feature_correlation.png", dpi=150, bbox_inches="tight")
plt.show()
"""))

cells.append(md("""
## 9. Train / validation / test split (70% / 15% / 15%)

As specified in the proposal:
- **70%** training — learn the trees  
- **15%** validation — tune hyperparameters  
- **15%** test — final unbiased evaluation  

Stratified splitting keeps class proportions similar in every split.  
Min-Max scaling is fit on **train only**, then applied to validation and test.
"""))

cells.append(code("""
X = df_fe[ALL_FEATURES]
y = df_fe["label"]

# First split: 70% train, 30% temp
X_train, X_temp, y_train, y_temp = train_test_split(
    X, y,
    test_size=0.30,
    random_state=RANDOM_STATE,
    stratify=y,
)

# Second split: half of the 30% -> 15% validation, 15% test
X_val, X_test, y_val, y_test = train_test_split(
    X_temp, y_temp,
    test_size=0.50,
    random_state=RANDOM_STATE,
    stratify=y_temp,
)

# Fit scaler on training features only
scaler = MinMaxScaler()
X_train_s = pd.DataFrame(scaler.fit_transform(X_train), columns=ALL_FEATURES, index=X_train.index)
X_val_s = pd.DataFrame(scaler.transform(X_val), columns=ALL_FEATURES, index=X_val.index)
X_test_s = pd.DataFrame(scaler.transform(X_test), columns=ALL_FEATURES, index=X_test.index)

print(f"Train:      {X_train_s.shape[0]}  ({X_train_s.shape[0]/len(X):.1%})")
print(f"Validation: {X_val_s.shape[0]}  ({X_val_s.shape[0]/len(X):.1%})")
print(f"Test:       {X_test_s.shape[0]}  ({X_test_s.shape[0]/len(X):.1%})")
print("\\nTrain class counts:\\n", y_train.value_counts())
print("\\nNormalised train sample:")
display(X_train_s.head())
"""))

cells.append(md("""
## 10. Model training — Random Forest

Random Forest is the primary classifier in the proposal because it:
- handles non-linear multi-sensor relationships  
- is robust to mixed feature scales  
- provides feature importance for explainability  
- stays light enough for edge / gateway deployment after export
"""))

cells.append(code("""
# Baseline RF
rf_base = RandomForestClassifier(
    n_estimators=200,
    max_depth=None,
    min_samples_leaf=2,
    class_weight="balanced",
    random_state=RANDOM_STATE,
    n_jobs=-1,
)
rf_base.fit(X_train_s, y_train)

y_val_pred_base = rf_base.predict(X_val_s)
print("Baseline RF — Validation accuracy:", round(accuracy_score(y_val, y_val_pred_base), 4))
print("Baseline RF — Validation macro-F1:", round(f1_score(y_val, y_val_pred_base, average="macro"), 4))
print("\\nValidation classification report (baseline):")
print(classification_report(y_val, y_val_pred_base, labels=CLASSES))
"""))

cells.append(md("""
### 10.1 Hyperparameter tuning on the validation split (Grid Search + CV)
"""))

cells.append(code("""
param_grid = {
    "n_estimators": [100, 200, 300],
    "max_depth": [8, 12, 16, None],
    "min_samples_split": [2, 5],
    "min_samples_leaf": [1, 2, 4],
}

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

grid = GridSearchCV(
    estimator=RandomForestClassifier(
        class_weight="balanced",
        random_state=RANDOM_STATE,
        n_jobs=-1,
    ),
    param_grid=param_grid,
    scoring="f1_macro",
    cv=cv,
    n_jobs=-1,
    verbose=1,
)

# Tune using train + validation together (still keep test untouched)
X_tune = pd.concat([X_train_s, X_val_s])
y_tune = pd.concat([y_train, y_val])
grid.fit(X_tune, y_tune)

print("Best params:", grid.best_params_)
print("Best CV macro-F1:", round(grid.best_score_, 4))

rf = grid.best_estimator_
"""))

cells.append(md("""
## 11. Testing, validation metrics, and interpretation
"""))

cells.append(code("""
# Hold-out validation metrics with the tuned model
y_val_pred = rf.predict(X_val_s)
y_test_pred = rf.predict(X_test_s)

print("=== VALIDATION ===")
print("Accuracy:", round(accuracy_score(y_val, y_val_pred), 4))
print("Macro-F1:", round(f1_score(y_val, y_val_pred, average="macro"), 4))
print(classification_report(y_val, y_val_pred, labels=CLASSES))

print("=== TEST (final) ===")
print("Accuracy:", round(accuracy_score(y_test, y_test_pred), 4))
print("Macro-F1:", round(f1_score(y_test, y_test_pred, average="macro"), 4))
print(classification_report(y_test, y_test_pred, labels=CLASSES))
"""))

cells.append(code("""
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

ConfusionMatrixDisplay.from_predictions(
    y_val, y_val_pred, labels=CLASSES, ax=axes[0], cmap="Blues", xticks_rotation=30
)
axes[0].set_title("Validation confusion matrix")

ConfusionMatrixDisplay.from_predictions(
    y_test, y_test_pred, labels=CLASSES, ax=axes[1], cmap="Greens", xticks_rotation=30
)
axes[1].set_title("Test confusion matrix")

plt.tight_layout()
plt.savefig(OUT_DIR / "07_confusion_matrices.png", dpi=150, bbox_inches="tight")
plt.show()
"""))

cells.append(code("""
# 5-fold CV on the combined train+val set for a stability check
cv_scores = cross_val_score(rf, X_tune, y_tune, cv=cv, scoring="f1_macro", n_jobs=-1)
print("5-fold CV macro-F1:", np.round(cv_scores, 4))
print("Mean +/- std:", round(cv_scores.mean(), 4), "+/-", round(cv_scores.std(), 4))
"""))

cells.append(code("""
importances = pd.Series(rf.feature_importances_, index=ALL_FEATURES).sort_values(ascending=False)
print(importances.round(4))

plt.figure(figsize=(9, 5))
sns.barplot(x=importances.values, y=importances.index, palette="viridis")
plt.title("Random Forest feature importance")
plt.xlabel("Importance")
plt.tight_layout()
plt.savefig(OUT_DIR / "08_feature_importance.png", dpi=150, bbox_inches="tight")
plt.show()
"""))

cells.append(md("""
## 12. Save model artefacts for deployment

Saved files (under `ml/models/`):
- `rf_tomato_spoilage.joblib` — trained Random Forest  
- `minmax_scaler.joblib` — Min-Max scaler fitted on training data  
- `label_classes.joblib` — class name order  
- `feature_names.joblib` — exact feature order expected at inference
"""))

cells.append(code("""
bundle = {
    "model": rf,
    "scaler": scaler,
    "features": ALL_FEATURES,
    "classes": CLASSES,
    "mq9_min": float(mq9_min),
    "mq9_max": float(mq9_max),
    "mq135_min": float(mq135_min),
    "mq135_max": float(mq135_max),
}

joblib.dump(rf, MODEL_DIR / "rf_tomato_spoilage.joblib")
joblib.dump(scaler, MODEL_DIR / "minmax_scaler.joblib")
joblib.dump(CLASSES, MODEL_DIR / "label_classes.joblib")
joblib.dump(ALL_FEATURES, MODEL_DIR / "feature_names.joblib")
joblib.dump(bundle, MODEL_DIR / "rf_bundle.joblib")

print("Saved model artefacts to:", MODEL_DIR.resolve())
for p in sorted(MODEL_DIR.glob("*.joblib")):
    print(" -", p.name)
"""))

cells.append(md("""
## 13. Inference helper — predict from a live ESP32 reading

Pass one row of raw sensor values (same units as training).  
The helper rebuilds engineered features, normalises, and returns the predicted class + probabilities.
"""))

cells.append(code("""
def predict_spoilage(temperature, humidity, co2, mq9, mq135, model=rf, scaler=scaler):
    row = pd.DataFrame([{
        "temperature": temperature,
        "humidity": humidity,
        "co2": co2,
        "mq9": mq9,
        "mq135": mq135,
    }])
    row = extract_features(row)
    x = scaler.transform(row[ALL_FEATURES])
    pred = model.predict(x)[0]
    proba = model.predict_proba(x)[0]
    proba_map = dict(zip(model.classes_, np.round(proba, 3)))
    return pred, proba_map


# Example readings
examples = [
    {"name": "Healthy store", "temperature": 20, "humidity": 70, "co2": 480, "mq9": 60, "mq135": 600},
    {"name": "Wet store", "temperature": 24, "humidity": 95, "co2": 520, "mq9": 70, "mq135": 750},
    {"name": "Fruit decay risk", "temperature": 29, "humidity": 84, "co2": 1100, "mq9": 140, "mq135": 1600},
    {"name": "Mould risk", "temperature": 27, "humidity": 90, "co2": 850, "mq9": 80, "mq135": 1400},
]

for ex in examples:
    label, probs = predict_spoilage(
        ex["temperature"], ex["humidity"], ex["co2"], ex["mq9"], ex["mq135"]
    )
    print(f"{ex['name']:20s} -> {label:20s}  probs={probs}")
"""))

cells.append(md("""
## 14. Notes for your FYP write-up and next steps

### What this notebook already covers
- Column-wise collection from the three datasets you specified  
- Preprocessing, Min-Max normalisation, feature engineering graphs, feature extraction  
- Random Forest training, validation, testing, confusion matrices, feature importance  
- Saved artefacts ready for a Python gateway / dashboard that talks to the ESP32  

### Important limitations (be honest in the report)
1. The three public datasets are **not time-synchronised**; fusion + rule labelling is a **proxy** until your lab collects labelled ESP32 sessions.  
2. FreshLab `temperature_c` is missing, so Dataset 3 temperature is imputed from storage-condition ranges.  
3. Scores on this fused set can look strong because labels come from rules on the same features — replace labels with **experimental ground truth** as soon as you have it.  

### Next practical steps with your hardware
1. Log ESP32 CSV rows: `timestamp,temperature,humidity,co2_or_mq135_cal,mq9,mq135,label`  
2. Point this notebook at that CSV (swap Section 4 fusion for a direct load)  
3. Re-train and re-export `rf_bundle.joblib`  
4. Show class on the OLED and push alerts over Wi-Fi  

### Class mapping used here (dashboard / backend ids)
`normal` · `high_moisture_hazard` · `fruit_decay` · `mould_growth`  
Labels: Normal · High Moisture Hazard · Fruit Decay · Mould Growth
"""))

nb = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "name": "python",
            "pygments_lexer": "ipython3",
        },
    },
    "cells": cells,
}

nb_path.write_text(json.dumps(nb, indent=1), encoding="utf-8")
print("Wrote", nb_path)
print("Cells:", len(cells))
