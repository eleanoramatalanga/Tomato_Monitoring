# Tomato Spoilage ML (Random Forest)

Notebook for the Final Year Project ML subsystem:

**Hardware:** ESP32 + DHT22 + MQ-9 + MQ-135 + OLED  
**Classes:** `Normal`, `High Moisture Risk`, `Mold Growth`, `Insect Infested`

## Files

| Path | Purpose |
|------|---------|
| `tomato_spoilage_random_forest.ipynb` | Main structured ML notebook |
| `requirements.txt` | Python dependencies |
| `outputs/` | Plots + fused labelled CSV |
| `models/` | Saved Random Forest + MinMax scaler |

## Datasets used (from `../Dataset`)

1. `environmental2025.csv` → `co2`, `temperature`, `humidity`
2. `Tomato D1.csv` … `tomato D5.csv` → `MQ9`, `MQ135`
3. FreshLab `environmental_readings.csv` → tomato-store `humidity` (+ imputed temperature by storage condition)

## How to run

```bash
cd "C:\Users\HP\Downloads\Final Year Project\ml"
pip install -r requirements.txt
```

Then open `tomato_spoilage_random_forest.ipynb` in VS Code / Jupyter and **Run All**.

## Important note

Public datasets are not time-synchronised. The notebook builds a balanced labelled table by sampling real sensor values inside tomato-condition windows. Replace this with your own labelled ESP32 logs when available.
