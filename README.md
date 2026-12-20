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

`.env` must contain:

```
VITE_DATA_MODE=live
VITE_API_URL=http://localhost:8000
```

Restart `npm run dev` after changing `.env`.

Set `VITE_DATA_MODE=mock` only for the old in-browser simulator (no trained model).

## Raspberry Pi + ESP32 + CSV

Follow **`docs/PI_MODEL_AND_CSV_GUIDE.md`**: clone onto the Pi, run the Random Forest, connect the ESP32 by USB cable, collect `dataset.csv`, label it, and retrain.

Read `docs/CONTRACTS.md` for shared IDs and API shapes.
