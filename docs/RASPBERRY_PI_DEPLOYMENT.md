# Raspberry Pi 5 + ESP32 + Random Forest (TomatoGuard)

**Start here for the chosen USB path:** `docs/PI_MODEL_AND_CSV_GUIDE.md`.
That guide clones the repo onto the Pi, loads the Random Forest, connects the ESP32 by USB cable, writes the Excel CSV, and retrains from labelled rows.

This longer note matches the current project contracts in `docs/CONTRACTS.md`.

**Roles**

| Device | Job |
|---|---|
| **ESP32** | Read DHT22 / MQ-9 / MQ-135 / MLX90614 (or your fitted sensors), send JSON every ~60 s |
| **Raspberry Pi 5** | Run FastAPI backend, load `rf_bundle.joblib`, classify, store DB, serve dashboard API |
| **Laptop / phone** | Open the React dashboard against the Pi’s IP |

```text
Option A (Wi‑Fi):
  ESP32  --WiFi POST /api/readings-->  Raspberry Pi 5 (FastAPI + RF model + SQLite)

Option B (cable — recommended for lab / no Wi‑Fi dependency):
  ESP32  --USB serial JSON lines-->  Pi serial bridge  -->  localhost:8000/api/readings
                                         |
                                         +--> dashboard (browser on same LAN as Pi, or on the Pi)
```

Do **not** try to run the full Random Forest on the ESP32. Keep inference on the Pi.

**Cable vs Wi‑Fi:** Yes, you can skip Wi‑Fi on the ESP32. Plug the ESP32 into the Pi with a **USB data cable**. The ESP32 prints one JSON reading per line; a small Python bridge on the Pi reads the serial port and POSTs into the same `/api/readings` API. The model and dashboard do not change.

---

## 1. Prepare the Pi

### 1.1 OS packages

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip git
```

### 1.2 Clone / copy the project

```bash
cd ~
git clone https://github.com/eleanoramatalanga/Tomato_Monitoring.git
cd Tomato_Monitoring
git checkout ml   # or the branch that has ml/models + backend
```

If Git is awkward, copy the whole folder over USB/SCP, including:

- `backend/`
- `ml/models/rf_bundle.joblib`
- `ml/train_model.py` (for later retrain)

### 1.3 Python env on the Pi

```bash
cd ~/Tomato_Monitoring/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 1.4 Confirm the model loads

```bash
cd ~/Tomato_Monitoring/backend
source .venv/bin/activate
python -c "from app.predictor import RandomForestPredictor; p=RandomForestPredictor(); print(p.model_version)"
```

You should see something like `rf-tomato-v3`.

### 1.5 Start the API (bind to the LAN)

```bash
cd ~/Tomato_Monitoring/backend
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Find the Pi IP:

```bash
hostname -I
```

Example: `192.168.1.50`

Test from your laptop:

```text
http://192.168.1.50:8000/docs
http://192.168.1.50:8000/health
```

### 1.6 Point the dashboard at the Pi

On the PC that runs the frontend, `.env`:

```env
VITE_DATA_MODE=live
VITE_API_URL=http://192.168.1.50:8000
```

Restart `npm run dev`.

Optional later: serve the built frontend from the Pi with Nginx.

---

## 2. Link ESP32 → Raspberry Pi

### 2.0 Recommended for your setup: USB cable (no ESP32 Wi‑Fi)

Use a **USB data cable** (not charge-only) from ESP32 → Pi USB port.

```text
ESP32 sensors → Serial.println(JSON) → /dev/ttyUSB0 or /dev/ttyACM0 on Pi
                                      → serial_bridge.py
                                      → POST http://127.0.0.1:8000/api/readings
                                      → Random Forest → dashboard
```

**ESP32 sketch idea** (no Wi‑Fi libraries needed):

```cpp
#include <ArduinoJson.h>

void setup() {
  Serial.begin(115200);
  // init DHT / MQ / MLX
}

void loop() {
  StaticJsonDocument<512> doc;
  doc["unit_id"] = "unitA";
  doc["device_id"] = "esp32-01";
  doc["seq"] = millis() / 1000;
  doc["temperature_c"] = /* DHT temp */;
  doc["humidity_rh"] = /* DHT RH */;
  doc["mq135_raw"] = analogRead(/* pin */);
  doc["mq9_raw"] = analogRead(/* pin */);
  doc["object_temp_c"] = /* MLX object */;
  doc["mlx_ambient_c"] = /* MLX ambient */;
  doc["data_source"] = "device";
  serializeJson(doc, Serial);
  Serial.println();   // one JSON object per line
  delay(60000);
}
```

**On the Pi** — find the port:

```bash
ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
# often /dev/ttyUSB0 or /dev/ttyACM0
sudo usermod -aG dialout $USER   # then log out/in once
```

**Bridge script** (`backend/serial_bridge.py` — create this on the Pi):

```python
import json, time, urllib.request
import serial  # pip install pyserial

PORT = "/dev/ttyUSB0"          # change if needed
BAUD = 115200
API = "http://127.0.0.1:8000/api/readings"

ser = serial.Serial(PORT, BAUD, timeout=2)
time.sleep(2)
print("listening on", PORT)

while True:
    line = ser.readline().decode("utf-8", errors="ignore").strip()
    if not line or not line.startswith("{"):
        continue
    try:
        payload = json.loads(line)
    except json.JSONDecodeError:
        print("bad line:", line[:120])
        continue
    body = json.dumps(payload).encode()
    req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            snap = json.load(resp)
        pred = (snap.get("prediction") or {}).get("predicted_class")
        print("ok ->", pred)
    except Exception as e:
        print("post failed:", e)
```

Run with API already up:

```bash
cd ~/Tomato_Monitoring/backend
source .venv/bin/activate
pip install pyserial
python serial_bridge.py
```

**UART wires (optional alternative to USB):** ESP32 TX→Pi RX (GPIO), RX→Pi TX, common GND, 3.3 V logic only. USB is simpler for the FYP.

### 2.1 Network (only if you use Wi‑Fi instead of cable)

- ESP32 and Pi on the **same Wi‑Fi**
- Pi IP fixed (DHCP reservation on the router is best)
- Firewall on Pi must allow TCP **8000**

### 2.2 What the reading JSON must contain

Same fields for **cable or Wi‑Fi**. Over cable the ESP32 prints them as a line; over Wi‑Fi it POSTs them.

`POST http://<PI_IP_or_localhost>:8000/api/readings`  
`Content-Type: application/json`

```json
{
  "unit_id": "unitA",
  "device_id": "esp32-01",
  "seq": 1,
  "temperature_c": 22.4,
  "humidity_rh": 78.0,
  "mq135_raw": 1450,
  "mq9_raw": 980,
  "object_temp_c": 23.1,
  "mlx_ambient_c": 22.6,
  "sensor_status": {
    "dht11": "ok",
    "mq135": "ok",
    "mq9": "ok",
    "mlx90614": "ok"
  },
  "data_source": "device"
}
```

Notes:

- Field names must stay **snake_case** as above.
- `object_minus_ambient_c` is computed on the server — do not invent a different feature list.
- Use `"data_source": "device"` for real hardware (not `"mock"`).
- Sampling target: **every 60 seconds** (matches `sampling.ts`).

### 2.3 ESP32 sketch outline (Arduino / PlatformIO)

Concept only — fill in your Wi‑Fi SSID/password and pin map:

```cpp
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

const char* WIFI_SSID = "YOUR_WIFI";
const char* WIFI_PASS = "YOUR_PASSWORD";
const char* PI_URL = "http://192.168.1.50:8000/api/readings";

void setup() {
  Serial.begin(115200);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) delay(500);
  // init DHT / MQ / MLX here
}

void loop() {
  float t = /* DHT temperature */;
  float h = /* DHT humidity */;
  int mq135 = analogRead(/* MQ135 pin */);
  int mq9 = analogRead(/* MQ9 pin */);
  float obj = /* MLX object */;
  float amb = /* MLX ambient */;

  StaticJsonDocument<512> doc;
  doc["unit_id"] = "unitA";
  doc["device_id"] = "esp32-01";
  doc["seq"] = millis() / 1000;
  doc["temperature_c"] = t;
  doc["humidity_rh"] = h;
  doc["mq135_raw"] = mq135;
  doc["mq9_raw"] = mq9;
  doc["object_temp_c"] = obj;
  doc["mlx_ambient_c"] = amb;
  doc["data_source"] = "device";

  String body;
  serializeJson(doc, body);

  HTTPClient http;
  http.begin(PI_URL);
  http.addHeader("Content-Type", "application/json");
  int code = http.POST(body);
  Serial.printf("POST %d\n", code);
  if (code > 0) Serial.println(http.getString()); // includes predicted_class
  http.end();

  delay(60000);
}
```

On success the Pi response includes the prediction, e.g. `"predicted_class": "mould_growth"`.  
You can also show that class on the ESP32 OLED.

### 2.4 Alternative: MQTT (later)

Contracts already define:

- ESP32 publishes `tomatoguard/storage/unitA/sensors`
- Pi/backend consumes and runs the same ingest pipeline

Start with **HTTP POST** (simplest). Add MQTT when Wi‑Fi / broker (Mosquitto on the Pi) is stable.

---

## 3. Load / use the model on the Pi (already wired)

The backend loads this file at startup:

```text
Tomato_Monitoring/ml/models/rf_bundle.joblib
```

It contains:

- Random Forest
- MinMax scaler
- Feature name order
- Class IDs: `normal`, `high_moisture_hazard`, `fruit_decay`, `mould_growth`

Flow on every ESP32 reading:

1. Store reading in SQLite  
2. Build feature vector  
3. `RandomForestPredictor.predict(...)`  
4. Store `ml_results`  
5. Raise alert if class ≠ `normal`  
6. Dashboard polls `/api/units/unitA/latest`

To replace the model file after retrain:

```bash
# copy new bundle onto the Pi, then restart uvicorn
pkill -f uvicorn
cd ~/Tomato_Monitoring/backend
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## 4. Collect 24 hours of data, then retrain

### 4.1 What “24 hours” means

At 1 reading / minute → about **1440 rows / day / unit**.  
That is useful **only if rows are labelled**.

### 4.2 Logging for retrain

Export from the Pi DB, or append CSV on ingest. Minimum CSV columns:

```text
temperature_c,humidity_rh,mq135_raw,mq9_raw,object_temp_c,mlx_ambient_c,object_minus_ambient_c,label,unit_id,timestamp
```

`label` must be one of:

- `normal`
- `high_moisture_hazard`
- `fruit_decay`
- `mould_growth`

### 4.3 How to label

During the 24 h trial, keep a simple logbook, e.g.:

| Time window | Observed condition | label |
|---|---|---|
| 08:00–14:00 | healthy store | `normal` |
| 14:00–18:00 | condensation / wet air | `high_moisture_hazard` |
| … | visible mould | `mould_growth` |
| … | soft rotting fruit | `fruit_decay` |

Then merge the logbook onto the CSV timestamps (or label whole sessions).

### 4.4 Retrain on the Pi (or on your laptop, then copy)

Put the labelled CSV at e.g. `ml/data/day1_labelled.csv`, then either:

**A. Extend `ml/train_model.py`** to accept a real CSV path, or  
**B. Quick retrain script** (same feature order as the dashboard):

```bash
cd ~/Tomato_Monitoring
source backend/.venv/bin/activate
python - <<'PY'
import joblib, pandas as pd
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

FEATURES = [
  "temperature_c","humidity_rh","mq135_raw","mq9_raw",
  "object_temp_c","mlx_ambient_c","object_minus_ambient_c",
]
CLASSES = ["normal","high_moisture_hazard","fruit_decay","mould_growth"]

# Combine old fused set + new 24h labels (recommended)
old = pd.read_csv("ml/outputs/fused_labelled_dataset.csv")
new = pd.read_csv("ml/data/day1_labelled.csv")
# ensure object_minus_ambient_c exists on new
if "object_minus_ambient_c" not in new.columns:
    new["object_minus_ambient_c"] = new["object_temp_c"] - new["mlx_ambient_c"]
df = pd.concat([old[FEATURES+["label"]], new[FEATURES+["label"]]], ignore_index=True)

X, y = df[FEATURES], df["label"]
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
scaler = MinMaxScaler()
Xtr_s = scaler.fit_transform(Xtr)
rf = RandomForestClassifier(n_estimators=200, max_depth=12, class_weight="balanced", random_state=42, n_jobs=-1)
rf.fit(Xtr_s, ytr)
print("test score", rf.score(scaler.transform(Xte), yte))

bundle = {
  "model": rf,
  "scaler": scaler,
  "features": FEATURES,
  "classes": CLASSES,
  "model_version": "rf-tomato-v4-24h",
}
Path("ml/models").mkdir(exist_ok=True)
joblib.dump(bundle, "ml/models/rf_bundle.joblib")
print("saved ml/models/rf_bundle.joblib")
PY
```

Then restart uvicorn so it loads the new bundle.

### 4.5 Optional: nightly cron

```bash
crontab -e
```

Example (retrain at 02:00 if a labelled file exists — you still need labels):

```cron
0 2 * * * /home/pi/Tomato_Monitoring/backend/.venv/bin/python /home/pi/Tomato_Monitoring/ml/retrain_from_csv.py >> /home/pi/tomatoguard_retrain.log 2>&1
```

**Important:** automatic retrain without human labels will not improve the model. Automate **collection** every day; automate **retrain** only after labelling.

---

## 5. Suggested deployment checklist

1. Copy project + `rf_bundle.joblib` to Pi  
2. `uvicorn --host 0.0.0.0 --port 8000`  
3. Dashboard `.env` → Pi IP  
4. ESP32 joins Wi‑Fi, POSTs `/api/readings` every 60 s  
5. Overview shows class with `source: trained_model`  
6. Save 24 h device CSV + label sessions  
7. Retrain → overwrite `rf_bundle.joblib` → restart API  

---

## 6. Common failures

| Symptom | Likely cause |
|---|---|
| Dashboard “Waiting for first reading” | No ESP32/simulate POSTs, or wrong `VITE_API_URL` |
| ESP32 POST fails | Wrong Pi IP, Pi not on `0.0.0.0`, different Wi‑Fi |
| Prediction always wrong after hardware change | MQ ADC scale differs — collect real labelled data and retrain |
| Class name crash in UI | Bundle classes must match `src/config/classes.ts` IDs |

---

## 7. Class IDs (do not rename casually)

| id | Label |
|---|---|
| `normal` | Normal |
| `high_moisture_hazard` | High Moisture Hazard |
| `fruit_decay` | Fruit Decay |
| `mould_growth` | Mould Growth |
