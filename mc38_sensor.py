"""Read the MC-38 magnetic sensor."""

import time

from machine import Pin


class Mc38Sensor:
    """Reads an MC-38 connected between GND and a GPIO with an internal pull-up."""

    def __init__(self, pin: int, name: str = "mc38", debounce_ms: int = 50) -> None:
        """Configures the sensor pin.

        Args:
            pin: GPIO number to which the signal is connected.
            name: Identifier sent along with the value.
            debounce_ms: Minimum interval between valid changes.

        """
        self.name = name
        self._debounce_ms = debounce_ms
        self._pin = Pin(pin, Pin.IN, Pin.PULL_UP)
        self._last_change_ms = None
        self._pending_state = None

    def start(self) -> None:
        """Enables change detection using an interrupt."""
        self._pending_state = None
        self._pin.irq(trigger=Pin.IRQ_FALLING | Pin.IRQ_RISING, handler=self._on_change)

    def value(self) -> int:
        """Returns the current pin state."""
        return self._pin.value()

    def poll(self) -> int | None:
        """Returns the latest pending change, or ``None`` if there is none."""
        if self._pending_state is None:
            return None
        state = self._pending_state
        self._pending_state = None
        return state

    def _on_change(self, _pin: Pin) -> None:
        """Records a change while applying debounce."""
        now = time.ticks_ms()
        if self._last_change_ms is None or time.ticks_diff(now, self._last_change_ms) >= self._debounce_ms:
            self._last_change_ms = now
            self._pending_state = self._pin.value()
