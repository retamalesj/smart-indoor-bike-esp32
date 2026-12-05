# Coordinates the sensors and sends their data over Bluetooth BLE.
# Also copy mc38_sensor.py and ble_service.py to the ESP32.

import time

from ble_service import BleService
from mc38_sensor import Mc38Sensor

ENABLE_BLE = True

sensors = [Mc38Sensor(pin=18, name="mc38", pulse_level=0)]

for sensor in sensors:
    sensor.start()

ble = None
if ENABLE_BLE:
    ble = BleService()
    ble.start()
    for sensor in sensors:
        ble.send_message(f"{sensor.name}=0")
    print(f"BLE activo: {ble.name}")
else:
    print("Bluetooth desactivado")

while True:
    for sensor in sensors:
        interval_ms = sensor.poll_pulse()
        if interval_ms is not None:
            message = f"{sensor.name}={interval_ms}"
            print(message)
            if ble is not None:
                ble.send_message(message)

    if ble is not None:
        ble.update()

    time.sleep_ms(10)
