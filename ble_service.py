"""Bluetooth BLE service that publishes sensor data."""

import bluetooth
import time
from micropython import const

DEVICE_NAME = "smart-bike"
ADVERTISE_REFRESH_MS = 5_000
CONNECTION_WINDOW_MS = 20_000

SERVICE_UUID = bluetooth.UUID("12345678-1234-5678-1234-56789abcdef0")
STATE_UUID = bluetooth.UUID("12345678-1234-5678-1234-56789abcdef1")

_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_FLAG_READ = const(0x0002)
_FLAG_NOTIFY = const(0x0010)


class BleService:
    """Advertises the ESP32 and sends text notifications to BLE clients."""

    def __init__(self, name: str = DEVICE_NAME) -> None:
        """Prepares the service without turning on the Bluetooth radio.

        Args:
            name: Name used to advertise the ESP32.

        """
        self.name = name
        self._ble = bluetooth.BLE()
        self._connections: set[int] = set()
        self._state_handle: int | None = None
        self._needs_advertise = False
        self._last_advertise_ms = 0
        self._window_deadline_ms = 0
        self._advertising_stopped = False

    def start(self) -> None:
        """Turns on BLE, registers the service, and starts advertising."""
        if self._state_handle is not None:
            return

        self._ble.active(True)
        self._ble.config(gap_name=self.name)
        handles = self._ble.gatts_register_services(((SERVICE_UUID, ((STATE_UUID, _FLAG_READ | _FLAG_NOTIFY),)),))
        self._state_handle = handles[0][0]
        self._ble.irq(self._on_event)
        self._window_deadline_ms = time.ticks_add(time.ticks_ms(), CONNECTION_WINDOW_MS)
        self._advertising_stopped = False
        self._advertise()
        self._last_advertise_ms = time.ticks_ms()

    def stop(self) -> None:
        """Turns off BLE and clears the active connections."""
        self._ble.active(False)
        self._connections.clear()
        self._state_handle = None
        self._needs_advertise = False
        self._window_deadline_ms = 0
        self._advertising_stopped = True

    def send_message(self, message: str) -> None:
        """Updates the published value and notifies connected clients.

        Args:
            message: Text to send, for example ``"mc38=1"``.

        """
        if self._state_handle is None:
            return

        value = message.encode()
        self._ble.gatts_write(self._state_handle, value)
        for connection in list(self._connections):
            try:
                self._ble.gatts_notify(connection, self._state_handle, value)
            except OSError:
                self._connections.discard(connection)

    def update(self) -> None:
        """Keeps advertising only while the connection window is open."""
        if self._state_handle is None:
            return

        if not self._window_open():
            if not self._connections and not self._advertising_stopped:
                self._stop_advertising()
                self._advertising_stopped = True
            return

        now = time.ticks_ms()
        if self._needs_advertise or (not self._connections and time.ticks_diff(now, self._last_advertise_ms) >= ADVERTISE_REFRESH_MS):
            self._needs_advertise = False
            self._advertise()
            self._last_advertise_ms = now

    def _window_open(self) -> bool:
        """Returns whether new clients may still connect."""
        return time.ticks_diff(self._window_deadline_ms, time.ticks_ms()) > 0

    def _advertise(self) -> None:
        """Advertises the device name so a computer can find it."""
        payload = bytearray(b"\x02\x01\x06")
        payload += bytes([len(self.name) + 1, 0x09]) + self.name.encode()
        self._ble.gap_advertise(100_000, adv_data=payload)

    def _stop_advertising(self) -> None:
        """Stops advertising so no new clients can connect."""
        try:
            self._ble.gap_advertise(None)
        except OSError:
            pass

    def _on_event(self, event: int, data: tuple) -> None:
        """Tracks BLE client connections and disconnections."""
        if event == _IRQ_CENTRAL_CONNECT:
            self._connections.add(data[0])
        elif event == _IRQ_CENTRAL_DISCONNECT:
            self._connections.discard(data[0])
            self._needs_advertise = True
