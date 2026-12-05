# Coordinates sensors and sends their metrics over Bluetooth BLE.
# Also copy mc38_sensor.py, bike_metrics.py, and ble_service.py to the ESP32.

import json
import time

from bike_metrics import BikeMetrics
from ble_service import BleService, CONNECTION_WINDOW_MS
from mc38_sensor import Mc38Sensor

ENABLE_BLE = True
RADIUS_M = 0.075

sensors = [Mc38Sensor(pin=18, name="mc38", pulse_level=0)]
metrics = {sensor.name: BikeMetrics(radius_m=RADIUS_M) for sensor in sensors}

for sensor in sensors:
    sensor.start()

ble = None
if ENABLE_BLE:
    ble = BleService()
    ble.start()
    for sensor in sensors:
        initial = metrics[sensor.name].snapshot()
        initial["sensor"] = sensor.name
        ble.send_message(json.dumps(initial))
    print(f"BLE active: {ble.name} (connection window: {CONNECTION_WINDOW_MS // 1000} s)")
else:
    print("Bluetooth disabled")

while True:
    for sensor in sensors:
        interval_us = sensor.poll_pulse()
        if interval_us is not None:
            reading = metrics[sensor.name].add_pulse(interval_us if interval_us > 0 else None)
            reading["sensor"] = sensor.name
            message = json.dumps(reading)
            print(message)
            if ble is not None:
                ble.send_message(message)

    if ble is not None:
        ble.update()

    time.sleep_ms(10)
