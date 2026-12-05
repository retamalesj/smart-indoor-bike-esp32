"""Bike metrics calculation from sensor pulses."""

import math
from collections import deque


class BikeMetrics:
    """Calculates revolutions, distance, RPM, and speed from pulses."""

    def __init__(self, radius_m: float = 0.075, window: int = 5) -> None:
        """Configures the disc radius and the averaging window.

        Args:
            radius_m: Radius from the axis to the magnet, in meters.
            window: Number of intervals used for the averages.

        Raises:
            ValueError: If the radius or the window is invalid.

        """
        if radius_m <= 0:
            raise ValueError("Radius must be greater than zero.")
        if window < 1:
            raise ValueError("Window must contain at least one interval.")

        self.radius_m = radius_m
        self.circumference_m = 2.0 * math.pi * radius_m
        self._window = window
        self._revolutions = 0
        self._intervals_s = deque((), window)
        self._rpm = None
        self._speed_kmh = None
        self._average_rpm = None
        self._average_speed_kmh = None

    @property
    def distance_m(self) -> float:
        """Total distance traveled by the magnet, in meters."""
        return self._revolutions * self.circumference_m

    def add_pulse(self, interval_us: int | None) -> dict:
        """Adds a pulse and returns the updated metrics.

        Args:
            interval_us: Microseconds since the previous pulse, or ``None`` or
                ``0`` if this is the first pulse or the measurement restarted.

        Returns:
            A dictionary with the calculated values.

        """
        self._revolutions += 1

        if interval_us is None or interval_us <= 0:
            self._intervals_s = deque((), self._window)
            self._rpm = None
            self._speed_kmh = None
            self._average_rpm = None
            self._average_speed_kmh = None
        else:
            interval_s = interval_us / 1_000_000.0
            self._intervals_s.append(interval_s)
            self._rpm = 60.0 / interval_s
            self._speed_kmh = self.circumference_m / interval_s * 3.6
            average_interval_s = sum(self._intervals_s) / len(self._intervals_s)
            self._average_rpm = 60.0 / average_interval_s
            self._average_speed_kmh = self.circumference_m / average_interval_s * 3.6

        return self.snapshot()

    def snapshot(self) -> dict:
        """Returns the current metrics without adding a pulse."""
        return {
            "revolutions": self._revolutions,
            "distance_m": self.distance_m,
            "rpm": self._rpm,
            "speed_kmh": self._speed_kmh,
            "average_rpm": self._average_rpm,
            "average_speed_kmh": self._average_speed_kmh,
        }

    def reset(self) -> None:
        """Resets counters and intervals."""
        self._revolutions = 0
        self._intervals_s = deque((), self._window)
        self._rpm = None
        self._speed_kmh = None
        self._average_rpm = None
        self._average_speed_kmh = None
