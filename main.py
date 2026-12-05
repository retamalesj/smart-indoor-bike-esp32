# Coordinates the sensors and sends their data over Bluetooth BLE.
# Also copy mc38_sensor.py and ble_service.py to the ESP32.

import time

from ble_service import BleService
from mc38_sensor import Mc38Sensor

ENABLE_BLE = True

sensors = [Mc38Sensor(pin=18, name="mc38")]

for sensor in sensors:
    sensor.start()

states = {sensor.name: sensor.value() for sensor in sensors}

ble = None
if ENABLE_BLE:
    ble = BleService()
    ble.start()
    for sensor in sensors:
        ble.send_message(f"{sensor.name}={states[sensor.name]}")
    print(f"BLE activo: {ble.name}. Estados iniciales: {states}")
else:
    print(f"Bluetooth desactivado. Estados iniciales: {states}")

while True:
    for sensor in sensors:
        new_state = sensor.poll()
        if new_state is not None and new_state != states[sensor.name]:
            states[sensor.name] = new_state
            message = f"{sensor.name}={new_state}"
            print(message)
            if ble is not None:
                ble.send_message(message)

    if ble is not None:
        ble.update()

    time.sleep_ms(10)
