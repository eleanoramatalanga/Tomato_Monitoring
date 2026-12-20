"""
USB/UART bridge: read JSON lines from the ESP32 serial port and POST them
to the local TomatoGuard API (same /api/readings path the dashboard uses).

Usage (Pi, with uvicorn already running):
  source .venv/bin/activate
  python serial_bridge.py --port auto

ESP32 must print one JSON object per line (115200 baud) with fields matching
docs/CONTRACTS.md / ReadingIn.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    print("Install pyserial first:  pip install pyserial")
    sys.exit(1)


PREFERRED_PORTS = ("/dev/ttyUSB0", "/dev/ttyACM0", "/dev/ttyUSB1", "/dev/ttyACM1")


def find_port() -> str | None:
    existing = {p.device for p in list_ports.comports()}
    for candidate in PREFERRED_PORTS:
        if candidate in existing:
            return candidate
    usb_like = [
        p.device
        for p in list_ports.comports()
        if any(token in (p.device + " " + (p.description or "")).lower() for token in ("usb", "acm", "uart", "cp210", "ch340"))
    ]
    if usb_like:
        return usb_like[0]
    if existing:
        return sorted(existing)[0]
    return None


def post_reading(api: str, payload: dict) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(api, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.load(resp)


def main() -> None:
    ap = argparse.ArgumentParser(description="ESP32 serial → TomatoGuard API bridge")
    ap.add_argument("--port", default="auto", help="Serial device, or auto to pick ttyUSB/ttyACM")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--api", default="http://127.0.0.1:8000/api/readings")
    args = ap.parse_args()

    port = args.port
    if port == "auto":
        port = find_port()
        if not port:
            print("No serial device found. Plug in the ESP32 and pass --port /dev/ttyUSB0 or /dev/ttyACM0")
            sys.exit(1)

    ser = serial.Serial(port, args.baud, timeout=2)
    time.sleep(2)
    print(f"Listening on {port} @ {args.baud}; posting to {args.api}")

    while True:
        raw = ser.readline().decode("utf-8", errors="ignore").strip()
        if not raw or not raw.startswith("{"):
            continue
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            print("bad JSON:", raw[:160])
            continue

        payload.setdefault("data_source", "device")
        try:
            snap = post_reading(args.api, payload)
            pred = (snap.get("prediction") or {}).get("predicted_class", "none")
            print(f"posted seq={payload.get('seq')} -> {pred}")
        except urllib.error.URLError as e:
            print("API not reachable (is uvicorn running?):", e)
            time.sleep(2)
        except Exception as e:
            print("post failed:", e)


if __name__ == "__main__":
    main()
