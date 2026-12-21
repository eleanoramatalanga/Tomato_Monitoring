# TomatoGuard — run on a Windows laptop (VS Code) and on a Raspberry Pi 5

This guide matches **GitHub `main`** (same content as `ml`):

- Classes: **Normal**, **High Moisture Hazard**, **Fruit Decay**, **Mould Growth**  
  (`normal`, `high_moisture_hazard`, `fruit_decay`, `mould_growth`)
- Trained model: `ml/models/rf_bundle.joblib`
- Compiled labelled CSV: `ml/outputs/project_training_dataset.csv`
- Dashboard default: **dataset mode** (plays the compiled CSV; no mock profiles)

---

# Part 1 — Run on your Windows laptop in VS Code

Use this to verify the model outputs and the dashboard before touching the Pi.

## 1.1 What you need

- Windows 10/11
- [VS Code](https://code.visualstudio.com/)
- [Git](https://git-scm.com/download/win)
- [Node.js LTS](https://nodejs.org/) (includes `npm`)
- [Python 3.10+](https://www.python.org/downloads/) — tick **Add python.exe to PATH**

## 1.2 Clone and open in VS Code

In **PowerShell** or the VS Code terminal:

```powershell
cd $HOME\Downloads
git clone https://github.com/eleanoramatalanga/Tomato_Monitoring.git
cd Tomato_Monitoring
git checkout main
git pull origin main
code .
```

In VS Code: **Terminal → New Terminal** (PowerShell).

Confirm the model and CSV are present:

```powershell
dir ml\models\rf_bundle.joblib
dir ml\outputs\project_training_dataset.csv
```

## 1.3 Create `.env` for the dashboard

From the repo root:

```powershell
Copy-Item .env.example .env
```

Default contents (dataset mode — no backend required for the UI):

```env
VITE_DATA_MODE=dataset
VITE_API_URL=http://localhost:8000
```

## 1.4 Path A — Dashboard only (compiled dataset)

Fastest check that the UI and four class labels look right.

```powershell
cd $HOME\Downloads\Tomato_Monitoring
npm install
npm run dev
```

Open **http://localhost:5173/**

You should see:

- A green **Dataset** badge (not “Mock data”)
- Banner: readings come from the compiled project CSV
- Overview cycling through labelled storage conditions:
  **Normal · High Moisture Hazard · Fruit Decay · Mould Growth**

Stop with `Ctrl+C` in that terminal when finished.

## 1.5 Path B — Backend + trained Random Forest (verify model outputs)

### Terminal 1 — create the Python venv and start the API

```powershell
cd $HOME\Downloads\Tomato_Monitoring\backend
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -c "from app.predictor import RandomForestPredictor; p=RandomForestPredictor(); print(p.model_version); print(p.class_ids)"
```

Expected print includes something like `rf-tomato-v4-compiled` and  
`['normal', 'high_moisture_hazard', 'fruit_decay', 'mould_growth']`.

Start the API (leave this terminal open):

```powershell
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Confirm the model is loaded

In a browser or a second terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/api/model
```

`/api/model` should show:

- `model_exists`: `True`
- `source`: `trained_model`
- a `model_version` string (not `mock-0`)

API docs: **http://127.0.0.1:8000/docs**

### Terminal 2 — post test readings (stand-in for the ESP32)

```powershell
cd $HOME\Downloads\Tomato_Monitoring\backend
.\.venv\Scripts\python simulate.py --scenario normal --interval 3 --count 5
.\.venv\Scripts\python simulate.py --scenario high_moisture_hazard --interval 3 --count 5
.\.venv\Scripts\python simulate.py --scenario fruit_decay --interval 3 --count 5
.\.venv\Scripts\python simulate.py --scenario mould_growth --interval 3 --count 5
```

Each line should print a predicted class from the Random Forest, for example:

```text
#1 sent, stored, predicted: mould_growth
```

### Terminal 3 — dashboard in live mode

Edit `.env` in the repo root:

```env
VITE_DATA_MODE=live
VITE_API_URL=http://localhost:8000
```

Then:

```powershell
cd $HOME\Downloads\Tomato_Monitoring
npm install
npm run dev
```

Open **http://localhost:5173/**

- Badge should say **Live**
- Overview should show the latest predicted class from the API
- Sensor cards should update as `simulate.py` posts readings

## 1.6 Optional — retrain from the compiled CSV on the laptop

```powershell
cd $HOME\Downloads\Tomato_Monitoring
.\backend\.venv\Scripts\python ml\train_model.py
```

Then reload the model without restarting everything:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/model/reload
Invoke-RestMethod http://127.0.0.1:8000/api/model
```

## 1.7 Laptop checklist

| Check | How |
|---|---|
| Four class labels in the UI | Dataset mode → Overview |
| Model file present | `dir ml\models\rf_bundle.joblib` |
| Model loads in Python | predictor print in §1.5 |
| API healthy | `http://127.0.0.1:8000/health` |
| Prediction from RF | `simulate.py` output + Overview in live mode |
| Compiled CSV | `ml\outputs\project_training_dataset.csv` |

---

# Part 2 — Load the model on a Raspberry Pi 5 and run it

Use this after the laptop check works. Full ESP32 USB + CSV collection detail also lives in `docs/PI_MODEL_AND_CSV_GUIDE.md`.

## 2.1 What you need

- Raspberry Pi 5 with Raspberry Pi OS (64-bit recommended)
- Network (to clone GitHub and optionally open the dashboard from a laptop)
- Optional later: ESP32 + USB **data** cable

## 2.2 Clone the repo on the Pi

On the Pi terminal:

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip git
cd ~
git clone https://github.com/eleanoramatalanga/Tomato_Monitoring.git
cd Tomato_Monitoring
git checkout main
git pull origin main
ls ml/models/rf_bundle.joblib
```

## 2.3 Install backend packages

```bash
cd ~/Tomato_Monitoring/backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## 2.4 Load and confirm the Random Forest

```bash
cd ~/Tomato_Monitoring/backend
source .venv/bin/activate
python -c "from app.predictor import RandomForestPredictor; p=RandomForestPredictor(); print(p.model_version); print(p.class_ids)"
```

You should see the compiled model version and the four class ids.

## 2.5 Start the API on the Pi

```bash
cd ~/Tomato_Monitoring/backend
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Leave this running. Find the Pi IP:

```bash
hostname -I
```

From a browser on the Pi or your laptop:

- `http://<PI-IP>:8000/health` → `{"status":"ok"}`
- `http://<PI-IP>:8000/api/model` → `source: trained_model`
- `http://<PI-IP>:8000/docs` → interactive API

## 2.6 Feed test readings on the Pi (no ESP32 yet)

Second terminal on the Pi:

```bash
cd ~/Tomato_Monitoring/backend
source .venv/bin/activate
python simulate.py --scenario mould_growth --interval 5 --count 10
```

Confirm predictions appear in the terminal and via:

```bash
curl http://127.0.0.1:8000/api/units/unitA/latest
```

## 2.7 Open the dashboard against the Pi

On your **Windows laptop** (repo already cloned):

Edit `.env`:

```env
VITE_DATA_MODE=live
VITE_API_URL=http://<PI-IP>:8000
```

```powershell
cd $HOME\Downloads\Tomato_Monitoring
npm install
npm run dev
```

Open **http://localhost:5173/** — Overview should show live predictions from the Pi.

Or run Node on the Pi itself the same way if you prefer.

## 2.8 Connect the ESP32 over USB (when ready)

1. Flash `esp32/tomatoguard_esp32/tomatoguard_esp32.ino` from a PC (Arduino IDE).
2. Plug the ESP32 into the Pi with a USB data cable.
3. On the Pi:

```bash
ls /dev/ttyUSB* /dev/ttyACM*
sudo usermod -aG dialout $USER
# log out and back in once after usermod
```

4. Keep the API running. New terminal:

```bash
cd ~/Tomato_Monitoring/backend
source .venv/bin/activate
python serial_bridge.py --port auto
```

You should see `posted seq=… -> <class>`. Readings also append to  
`backend/data/collected/dataset.csv` for Excel and later labelled retrain.

More detail: **`docs/PI_MODEL_AND_CSV_GUIDE.md`**.

## 2.9 Optional — start API on boot

```bash
sudo cp ~/Tomato_Monitoring/pi/tomatoguard-api.service /etc/systemd/system/
sudo cp ~/Tomato_Monitoring/pi/tomatoguard-serial.service /etc/systemd/system/
# edit User= and paths if your username is not pi
sudo systemctl daemon-reload
sudo systemctl enable --now tomatoguard-api.service
# enable serial only when the ESP32 is plugged in:
# sudo systemctl enable --now tomatoguard-serial.service
```

## 2.10 Pi checklist

| Check | How |
|---|---|
| Model on disk | `ls ml/models/rf_bundle.joblib` |
| Model loads | predictor one-liner in §2.4 |
| API up | `http://<PI-IP>:8000/health` |
| Trained source | `http://<PI-IP>:8000/api/model` |
| Predictions without ESP32 | `simulate.py` |
| Predictions with ESP32 | `serial_bridge.py` posts |
| Dashboard against Pi | laptop `.env` with `VITE_DATA_MODE=live` |

---

## Common problems

| Problem | Fix |
|---|---|
| `npm` / `py` not found | Reinstall Node / Python; reopen VS Code terminal |
| Dashboard still empty in live mode | API must be running; post with `simulate.py` or ESP32 |
| `ModuleNotFoundError: sklearn` | `pip install -r backend/requirements.txt` inside the venv |
| Pi `scikit-learn` install fails | `pip install --upgrade pip` then retry |
| Clone has no `ml/models` | You are not on latest `main`; run `git pull origin main` |
| Laptop cannot reach Pi API | Same Wi‑Fi/LAN; use `hostname -I` IP; allow port 8000 |

---

## Related docs

- `docs/PI_MODEL_AND_CSV_GUIDE.md` — ESP32 USB, Excel CSV collection, labelled retrain  
- `docs/CONTRACTS.md` — class ids and feature names  
- `ml/README.md` — compile CSV and train  
