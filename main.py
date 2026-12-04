from machine import Pin
import time

PIN_LABEL = "D18"
PIN = int(PIN_LABEL[1:])

sensor = Pin(PIN, Pin.IN, Pin.PULL_UP)
print(f"Leyendo {PIN_LABEL}.")

last = None
while True:
    value = sensor.value()
    if value != last:
        print(f"{PIN} = {value}")
        last = value
    time.sleep_ms(50)
