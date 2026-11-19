"""
Stand-in for the ESP32: posts simulated readings to the backend.
Every reading is labelled data_source="mock". Values are invented demo numbers, NOT experimental data.

Examples (run from the backend folder):
  python simulate.py --scenario normal_storage --interval 5 --count 12
  python simulate.py --unit unitB --scenario fruit_decay --interval 60
"""
import argparse
import json
import random
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

PROFILES = {  # temp, rh, mq135, mq9, object-minus-air
    "normal_storage": (18, 70, 900, 800, 0.2),
    "high_moisture_risk": (22, 95, 1200, 900, 0.3),
    "mold_growth": (24, 90, 1900, 1100, 1.0),
    "fruit_decay": (26, 82, 2600, 1900, 1.5),
}
DEVICES = {"unitA": "esp32-demo-01", "unitB": "esp32-demo-02"}


def noise(sd):
    return (random.random() + random.random() + random.random() - 1.5) * 2 * sd


def make_reading(unit, scenario, seq):
    temp, rh, g135, g9, delta = PROFILES[scenario]
    t = temp + noise(0.4)
    return {
        "unit_id": unit,
        "device_id": DEVICES.get(unit, "esp32-demo"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "seq": seq,
        "temperature_c": round(t, 2),
        "humidity_rh": round(min(100, max(0, rh + noise(1.2))), 2),
        "mq135_raw": int(min(4095, max(0, g135 + noise(g135 * 0.04)))),
        "mq9_raw": int(min(4095, max(0, g9 + noise(g9 * 0.04)))),
        "object_temp_c": round(t + delta + noise(0.2), 2),
        "mlx_ambient_c": round(t + 0.3 + noise(0.15), 2),
        "data_source": "mock",
        "mock_hint": scenario,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--unit", default="unitA")
    ap.add_argument("--scenario", default="normal_storage", choices=list(PROFILES))
    ap.add_argument("--interval", type=float, default=60, help="seconds between readings")
    ap.add_argument("--count", type=int, default=0, help="0 = run until stopped (Ctrl+C)")
    a = ap.parse_args()

    seq = 0
    while a.count == 0 or seq < a.count:
        seq += 1
        body = json.dumps(make_reading(a.unit, a.scenario, seq)).encode()
        req = urllib.request.Request(f"{a.url}/api/readings", data=body, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as resp:
                snap = json.load(resp)
            pred = snap["prediction"]["predicted_class"] if snap["prediction"] else "no prediction"
            print(f"#{seq} sent, stored, predicted: {pred}")
        except urllib.error.URLError as e:
            print(f"#{seq} failed: {e}  (is the server running?)")
        if a.count == 0 or seq < a.count:
            time.sleep(a.interval)


if __name__ == "__main__":
    main()
