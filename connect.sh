#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

sg dialout -c '.venv/bin/mpremote connect /dev/ttyUSB0 reset'
sleep 1
bluetoothctl --timeout 5 scan on >/dev/null 2>&1 || true
.venv/bin/python -u receive_ble.py
