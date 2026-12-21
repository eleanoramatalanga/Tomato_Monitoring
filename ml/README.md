# Tomato spoilage ML (Random Forest)

Classes (dashboard IDs):

- `normal` → Normal  
- `high_moisture_hazard` → High Moisture Hazard  
- `fruit_decay` → Fruit Decay  
- `mould_growth` → Mould Growth  

Features match `src/config/features.ts` / the FastAPI backend.

## Compile the project CSV (from the Dataset folder)

```bash
cd ml
python compile_dataset.py
```

Reads only the parameters this project needs from
`C:\Users\HP\Downloads\Final Year Project\Dataset` and writes:

- `outputs/project_training_dataset.csv` — train / val / test labelled table
- `../backend/data/project_dataset.csv`
- `../public/project_dataset.csv`
- `../src/data/dataset/project_readings.json` — dashboard dataset mode

## Train

```bash
cd ml
python compile_dataset.py
python train_model.py
```

Writes `models/rf_bundle.joblib` used by `backend/app/predictor.py`.

`tomato_spoilage_random_forest.ipynb` and `train_model.py` use the same four
ids. Prefer `train_model.py` or `train_from_csv.py` when retraining for the Pi
and dashboard (`rf_bundle.joblib`).

## Realistic class windows

| Class | Temp °C | RH % | MQ-135 ADC | MQ-9 ADC | Object−air °C |
|---|---|---|---|---|---|
| Normal | 10–25 | 50–85 | 600–1100 | 500–950 | 0.0–0.4 |
| High Moisture Hazard | 15–28 | 90–99 | 900–1400 | 700–1100 | 0.2–0.6 |
| Fruit Decay | 24–32 | 75–92 | 2200–3200 | 1600–2600 | 1.2–2.5 |
| Mould Growth | 20–30 | 85–98 | 1600–2400 | 900–1400 | 0.8–1.6 |

## Retrain from collected ESP32 / Pi CSV

Only rows with a filled `label` column are used:

```bash
python train_from_csv.py --csv ../backend/data/collected/dataset.csv
```

See `docs/PI_MODEL_AND_CSV_GUIDE.md`.
