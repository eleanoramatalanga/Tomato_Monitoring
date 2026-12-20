# TomatoGuard backend (Phase 4a + trained RF)

The API loads `../ml/models/rf_bundle.joblib` and classifies every complete reading.
Until the ESP32 is connected, use `simulate.py` to post sensor-like values; the **model** (not `mock_hint`) decides the class.

## Setup

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Train the model once (from repo `ml/` folder):

```
..\.venv is optional — or:
cd ..\ml
python train_model.py
cd ..\backend
```

## Run API

```
.venv\Scripts\python -m uvicorn app.main:app --reload
```

Open http://localhost:8000/docs  
Database file: `tomatoguard.db` (delete it to start fresh).

## Feed readings (stand-in for ESP32)

```
.venv\Scripts\python simulate.py --scenario normal --interval 5 --count 12
.venv\Scripts\python simulate.py --scenario high_moisture_hazard --interval 5 --count 8
.venv\Scripts\python simulate.py --scenario mould_growth --interval 5 --count 8
.venv\Scripts\python simulate.py --scenario fruit_decay --interval 5 --count 8
```

Dashboard (repo root) with `.env`:

```
VITE_DATA_MODE=live
VITE_API_URL=http://localhost:8000
```

Then `npm run dev` — Overview should show **Trained model · pending ESP32 validation**.

## ESP32 over USB and CSV collection

```
pip install pyserial
python serial_bridge.py --port auto
```

Readings append to `data/collected/dataset.csv`. Label the `label` column, then:

```
python ../ml/train_from_csv.py --csv data/collected/dataset.csv
```

Full Pi steps: `docs/PI_MODEL_AND_CSV_GUIDE.md`.
