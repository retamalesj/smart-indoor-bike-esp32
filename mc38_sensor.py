"""Read the MC-38 magnetic sensor."""

import time

from machine import Pin


class Mc38Sensor:
    """Reads an MC-38 connected between GND and a GPIO with an internal pull-up."""

    def __init__(self, pin: int, name: str = "mc38", debounce_ms: int = 50, pulse_level: int = 0, max_interval_ms: int = 60_000) -> None:
        """Configures the sensor pin.

        Args:
            pin: GPIO number to which the signal is connected.
            name: Identifier sent along with the value.
            debounce_ms: Minimum interval between valid changes.
            pulse_level: Logic level that represents the magnet passing.
            max_interval_ms: Maximum pause before restarting the measurement.

        """
        self.name = name
        self.pulse_level = pulse_level
        self._debounce_ms = debounce_ms
        self._max_interval_ms = max_interval_ms
        self._pin = Pin(pin, Pin.IN, Pin.PULL_UP)
        self._last_change_ms = None
        self._last_pulse_us = None
        self._last_pulse_ms = None
        self._pending_state = None
        self._pending_interval_us = None
        self._pulse_pending = False

    def start(self) -> None:
        """Enables change detection using an interrupt."""
        self._pending_state = None
        self._pulse_pending = False
        self._last_pulse_us = None
        self._last_pulse_ms = None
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

    def poll_pulse(self) -> int | None:
        """Returns the latest pulse interval in microseconds, or ``None``.

        The first pulse and pulses after a long pause return ``0``.
        """
        if not self._pulse_pending:
            return None
        self._pulse_pending = False
        return self._pending_interval_us or 0

    def _on_change(self, _pin: Pin) -> None:
        """Records a change while applying debounce."""
        now_ms = time.ticks_ms()
        if self._last_change_ms is not None and time.ticks_diff(now_ms, self._last_change_ms) < self._debounce_ms:
            return

        self._last_change_ms = now_ms
        state = self._pin.value()
        self._pending_state = state

        if state != self.pulse_level:
            return

        now_us = time.ticks_us()
        if self._last_pulse_us is None:
            interval_us = None
        elif self._last_pulse_ms is not None and time.ticks_diff(now_ms, self._last_pulse_ms) > self._max_interval_ms:
            interval_us = None
        else:
            elapsed_us = time.ticks_diff(now_us, self._last_pulse_us)
            interval_us = elapsed_us if elapsed_us > 0 else None

        self._last_pulse_us = now_us
        self._last_pulse_ms = now_ms
        self._pending_interval_us = interval_us
        self._pulse_pending = True
