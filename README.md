# TomatoGuard

Classes: **Normal** · **High Moisture Hazard** · **Fruit Decay** · **Mould Growth**  
(`normal`, `high_moisture_hazard`, `fruit_decay`, `mould_growth`)

## Why Overview says “Waiting for the first reading…”

Live mode needs **both**:

1. Backend API running (`http://localhost:8000`)
2. At least one reading posted (`simulate.py` now, ESP32 later)

Empty storage-unit dropdown usually means the API was down when the page loaded (it retries every 5 s).

## Quick start — dashboard + trained model (no ESP32 yet)

**Terminal 1 — API**

```
cd backend
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — feed readings (stand-in for ESP32)**

```
cd backend
.\.venv\Scripts\python simulate.py --scenario mould_growth --interval 5
```

Other scenarios: `normal` · `high_moisture_hazard` · `fruit_decay` · `mould_growth`

**Terminal 3 — dashboard**

```
npm install
npm run dev
```

`.env` defaults:

```
VITE_DATA_MODE=dataset
VITE_API_URL=http://localhost:8000
```

`dataset` plays the compiled CSV from `ml/outputs/project_training_dataset.csv` (no mock profiles).  
Set `VITE_DATA_MODE=live` when the FastAPI backend / Pi is running.

Restart `npm run dev` after changing `.env`.

Build the CSV and retrain:

```
cd ml
python compile_dataset.py
python train_model.py
```

## Run guides

- **`docs/LAPTOP_AND_PI_RUN_GUIDE.md`** — step-by-step: VS Code on a Windows laptop, then load the model on a Raspberry Pi 5  
- **`docs/PI_MODEL_AND_CSV_GUIDE.md`** — ESP32 USB, Excel CSV collection, labelled retrain  

Read `docs/CONTRACTS.md` for shared IDs and API shapes.
