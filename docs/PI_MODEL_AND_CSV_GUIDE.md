# Raspberry Pi, ESP32, model, and CSV guide

This is the step-by-step path for TomatoGuard:

1. Put the Random Forest model on the Raspberry Pi and run it there.
2. Connect the ESP32 to the Pi with a USB cable (no Wi-Fi required on the ESP32).
3. Let the Pi write a CSV that opens in Excel and can be used to retrain the model.

Until this pull request is merged, clone the branch `cursor/pi-usb-model-csv`, not `main`. GitHub `main` does not contain the trained model. GitHub `ml` has an older notebook model and the previous class ids.

Classes used everywhere:

| id | Label |
|---|---|
| `normal` | Normal |
| `high_moisture_hazard` | High Moisture Hazard |
| `fruit_decay` | Fruit Decay |
| `mould_growth` | Mould Growth |

```text
ESP32 sensors
    |  USB serial, one JSON line per reading
    v
Raspberry Pi  (serial_bridge.py)
    |  POST http://127.0.0.1:8000/api/readings
    v
FastAPI + rf_bundle.joblib
    |  prediction + CSV row
    +--> dashboard
    +--> backend/data/collected/dataset.csv   (open in Excel)
```

Retrain uses **only** rows whose `label` column is filled. Model predictions are not labels.

---

## What you need

- Raspberry Pi 5 with Raspberry Pi OS
- ESP32, sensors, USB **data** cable
- Optional: a laptop on the same network as the Pi, to open the dashboard
- Arduino IDE (or PlatformIO) on a PC, to flash the ESP32 once

---

## Step 1 — Clone this repository onto the Pi

On the Pi:

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip git
cd ~
git clone https://github.com/eleanoramatalanga/Tomato_Monitoring.git
cd Tomato_Monitoring
```

If the PR is not merged yet, check out the PR branch:

```bash
git fetch origin
git checkout cursor/pi-usb-model-csv
```

Confirm the model file is present:

```bash
ls ml/models/rf_bundle.joblib
```

---

## Step 2 — Install Python packages on the Pi

```bash
cd ~/Tomato_Monitoring/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

If `scikit-learn` fails to install, update pip first:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## Step 3 — Start the API and load the model

```bash
cd ~/Tomato_Monitoring/backend
source .venv/bin/activate
python -c "from app.predictor import RandomForestPredictor; p=RandomForestPredictor(); print(p.model_version)"
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Leave this terminal open.

From a browser on the Pi or a laptop:

- `http://<PI-IP>:8000/health` should return `{"status":"ok"}`
- `http://<PI-IP>:8000/docs` is the API test page

Find the Pi IP with:

```bash
hostname -I
```

---

## Step 4 — Flash the ESP32 (USB, no Wi-Fi)

On a PC, open `esp32/tomatoguard_esp32/tomatoguard_esp32.ino` in Arduino IDE.

Install libraries:

- ArduinoJson
- DHT sensor library
- Adafruit MLX90614 Library
- Adafruit BusIO (dependency)

Set the board to your ESP32, check the pin numbers in the sketch (`DHTPIN`, `MQ135_PIN`, `MQ9_PIN`), then Upload.

The sketch prints one JSON object per line every 60 seconds. It does not join Wi-Fi.

---

## Step 5 — Connect ESP32 to the Pi with a USB cable

1. Plug the ESP32 into a Pi USB port with a data cable.
2. On the Pi:

```bash
ls /dev/ttyUSB* /dev/ttyACM*
sudo usermod -aG dialout $USER
```

Log out and back in once after `usermod`.

3. Keep the API running. In a second Pi terminal:

```bash
cd ~/Tomato_Monitoring/backend
source .venv/bin/activate
python serial_bridge.py --port auto
```

You should see lines like `posted seq=1 -> normal`.

If the port is not found, pass it explicitly, for example `--port /dev/ttyACM0`.

The bridge POSTs each JSON line to the local API. The API builds features, runs the Random Forest, stores the reading, and appends a CSV row.

---

## Step 6 — Open the dashboard

On a laptop (or on the Pi):

```bash
cd Tomato_Monitoring
```

Create `.env`:

```env
VITE_DATA_MODE=live
VITE_API_URL=http://<PI-IP>:8000
```

Then:

```bash
npm install
npm run dev
```

Overview should show the predicted class from the trained model.

Until the ESP32 is ready, you can still post test readings on the Pi:

```bash
cd ~/Tomato_Monitoring/backend
source .venv/bin/activate
python simulate.py --scenario normal --interval 5 --count 12
```

---

## Step 7 — Collect a CSV for Excel and training

Every accepted reading is appended to:

```text
~/Tomato_Monitoring/backend/data/collected/dataset.csv
```

The file uses UTF-8 with BOM so Excel opens it cleanly.

Columns include the seven model features, `predicted_class`, and `label`.

Download from a browser:

```text
http://<PI-IP>:8000/api/collection/dataset.csv
```

Or use **Settings → Dataset collection → Download CSV** on the dashboard.

Check collection status:

```text
http://<PI-IP>:8000/api/collection
```

---

## Step 8 — Label the CSV (required before retrain)

The model prediction is **not** a training label. Fill `label` with one of:

- `normal`
- `high_moisture_hazard`
- `fruit_decay`
- `mould_growth`

Two ways:

**A. Dashboard Settings**

1. Choose the observed class for the current storage session.
2. Click **Save session label** so new readings get that label.
3. Optionally click **Apply to unlabelled rows** for readings already collected during that session.

**B. Excel**

1. Open `dataset.csv`.
2. Fill the `label` column from your observation log (what you actually saw in the store).
3. Save as CSV UTF-8.
4. Copy the file back to `backend/data/collected/dataset.csv` on the Pi.

Collect enough labelled examples of every class. The trainer refuses to run unless each class has at least 10 labelled rows.

---

## Step 9 — Retrain on the Pi

Keep the API stopped or running; after retrain, reload the model.

```bash
cd ~/Tomato_Monitoring
source backend/.venv/bin/activate
python ml/train_from_csv.py --csv backend/data/collected/dataset.csv
```

Or click **Retrain labelled rows** on Settings. That endpoint ignores unlabelled rows.

Then reload without a full reboot:

```text
POST http://<PI-IP>:8000/api/model/reload
```

Or restart uvicorn.

Confirm:

```text
GET http://<PI-IP>:8000/api/model
```

should show `source: trained_model`.

---

## Step 10 — Optional: start API and serial bridge on boot

Edit the service files if your username is not `pi` or the repo is not in `/home/pi/Tomato_Monitoring`.

```bash
sudo cp ~/Tomato_Monitoring/pi/tomatoguard-api.service /etc/systemd/system/
sudo cp ~/Tomato_Monitoring/pi/tomatoguard-serial.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now tomatoguard-api.service
sudo systemctl enable --now tomatoguard-serial.service
```

The serial service uses `--port auto`, so it tries `/dev/ttyUSB0` and `/dev/ttyACM0`.

---

## Checks only you can do on the hardware

- ESP32 enumerates as `/dev/ttyUSB0` or `/dev/ttyACM0`
- Sensor pins match the sketch
- DHT / MLX readings are not `nan`
- MQ sensors have finished heater warm-up
- Pi and laptop can reach each other if the dashboard is not opened on the Pi
- You physically observe and label Normal / High Moisture Hazard / Fruit Decay / Mould Growth sessions

---

## Common problems

| Problem | What to check |
|---|---|
| Dashboard waiting for first reading | API running, serial bridge running, ESP32 printing JSON |
| `serial_bridge.py` cannot open port | data cable, `dialout` group, correct `/dev/tty*` |
| CSV not growing | POST succeeded; look at `backend/data/collected/dataset.csv` |
| Retrain refused | `label` empty, or fewer than 10 labelled rows per class |
| Model did not change after retrain | call `/api/model/reload` or restart uvicorn |
| Clone has no `ml/models` | you cloned `main` before this work was merged; use the PR branch |
