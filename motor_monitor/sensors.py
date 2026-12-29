"""Sensor types. Each sensor knows its column, unit and possible range."""

import math
from abc import ABC, abstractmethod


class Sensor(ABC):
    """Common behaviour of all sensors."""

    name = ""
    column = ""
    unit = ""

    @property
    @abstractmethod
    def valid_range(self):
        """Return the lowest and highest value that is physically possible."""

    def parse(self, text):
        """Convert CSV text to a number, or None if there is no number."""
        try:
            value = float(text)
        except (TypeError, ValueError):
            return None
        # float() accepts "nan" and "inf", which are not measurements
        return value if math.isfinite(value) else None

    def is_impossible(self, value):
        """Return True if a value is outside the possible range (R2)."""
        lowest, highest = self.valid_range
        return value < lowest or value > highest


class TemperatureSensor(Sensor):
    """Motor housing temperature."""

    name = "temperature"
    column = "temperature_c"
    unit = "°C"
    valid_range = (-20.0, 200.0)


class VibrationSensor(Sensor):
    """Vibration velocity, RMS."""

    name = "vibration"
    column = "vibration_mm_s"
    unit = "mm/s"
    valid_range = (0.0, 50.0)


class CurrentSensor(Sensor):
    """Motor supply current."""

    name = "current"
    column = "current_a"
    unit = "A"
    valid_range = (0.0, 100.0)


SENSORS = (TemperatureSensor(), VibrationSensor(), CurrentSensor())
