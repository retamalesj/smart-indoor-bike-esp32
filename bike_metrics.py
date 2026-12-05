import math
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MetricsSnapshot:
    """Metrics calculated after a sensor pulse."""

    revolutions: int
    distance_m: float
    rpm: float | None
    speed_kmh: float | None
    average_rpm: float | None
    average_speed_kmh: float | None


class BikeMetrics:
    """Calculates revolutions, distance, RPM, and speed from pulses."""

    def __init__(self, radius_m: float = 0.075, window: int = 5) -> None:
        """Configures the disc radius and the averaging window.

        Args:
            radius_m: Exact radius from the axis to the magnet, in meters.
            window: Number of intervals used for the averages.

        Raises:
            ValueError: If the radius or the window is invalid.

        """
        if radius_m <= 0:
            raise ValueError("El radio debe ser mayor que cero.")
        if window < 1:
            raise ValueError("La ventana debe contener al menos un intervalo.")

        self.radius_m = radius_m
        self.circumference_m = 2.0 * math.pi * radius_m
        self._revolutions = 0
        self._intervals_s: deque[float] = deque(maxlen=window)
        self._rpm: float | None = None
        self._speed_kmh: float | None = None
        self._average_rpm: float | None = None
        self._average_speed_kmh: float | None = None

    @property
    def distance_m(self) -> float:
        """Total distance traveled by the magnet, in meters."""
        return self._revolutions * self.circumference_m

    def add_pulse(self, interval_ms: int | None) -> MetricsSnapshot:
        """Adds a pulse and returns the updated metrics.

        Args:
            interval_ms: Milliseconds since the previous pulse, or ``None`` or
                ``0`` if this is the first pulse or the measurement restarted.

        Returns:
            A snapshot with the calculated values.

        """
        self._revolutions += 1

        if interval_ms is None or interval_ms <= 0:
            self._intervals_s.clear()
            self._rpm = None
            self._speed_kmh = None
            self._average_rpm = None
            self._average_speed_kmh = None
        else:
            interval_s = interval_ms / 1000.0
            self._intervals_s.append(interval_s)
            self._rpm = 60.0 / interval_s
            self._speed_kmh = self.circumference_m / interval_s * 3.6
            average_interval_s = sum(self._intervals_s) / len(self._intervals_s)
            self._average_rpm = 60.0 / average_interval_s
            self._average_speed_kmh = self.circumference_m / average_interval_s * 3.6

        return MetricsSnapshot(
            revolutions=self._revolutions,
            distance_m=self.distance_m,
            rpm=self._rpm,
            speed_kmh=self._speed_kmh,
            average_rpm=self._average_rpm,
            average_speed_kmh=self._average_speed_kmh,
        )

    def reset(self) -> None:
        """Resets counters and intervals."""
        self._revolutions = 0
        self._intervals_s.clear()
        self._rpm = None
        self._speed_kmh = None
        self._average_rpm = None
        self._average_speed_kmh = None
