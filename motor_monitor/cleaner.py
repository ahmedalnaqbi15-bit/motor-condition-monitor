"""Clean the readings of one motor (R2)."""

import logging

from motor_monitor.models import CleaningSummary
from motor_monitor.sensors import SENSORS

logger = logging.getLogger(__name__)


class DataCleaner:
    """Removes duplicates and impossible values, then fills short gaps."""

    def __init__(self, max_gap=5):
        self.max_gap = max_gap

    def clean(self, readings):
        """Return (cleaned readings in time order, CleaningSummary)."""
        summary = CleaningSummary(rows_read=len(readings))
        unique = self._remove_duplicates(readings, summary)
        for sensor in SENSORS:
            self._remove_impossible(unique, sensor, summary)
            self._fill_gaps(unique, sensor.name, summary)
        return unique, summary

    @staticmethod
    def _remove_duplicates(readings, summary):
        """Keep the first reading for each time stamp, in time order."""
        seen = set()
        unique = []
        for reading in readings:
            if reading.timestamp in seen:
                summary.duplicates += 1
                logger.warning(
                    "%s duplicate time stamp %s", reading.motor_id, reading.timestamp
                )
                continue
            seen.add(reading.timestamp)
            unique.append(reading)
        unique.sort(key=lambda reading: reading.timestamp)
        return unique

    @staticmethod
    def _remove_impossible(readings, sensor, summary):
        """Replace impossible values with None and count missing values."""
        for reading in readings:
            value = reading.values[sensor.name]
            if value is None:
                summary.missing += 1
            elif sensor.is_impossible(value):
                summary.impossible += 1
                reading.values[sensor.name] = None
                logger.warning(
                    "%s impossible %s %s at %s",
                    reading.motor_id, sensor.name, value, reading.timestamp,
                )

    def _fill_gaps(self, readings, name, summary):
        """Fill gaps of up to max_gap readings by linear interpolation."""
        last = None
        for index, reading in enumerate(readings):
            value = reading.values[name]
            if value is None:
                continue
            gap = index - last - 1 if last is not None else 0
            if 0 < gap <= self.max_gap:
                start = readings[last].values[name]
                step = (value - start) / (gap + 1)
                for offset in range(1, gap + 1):
                    readings[last + offset].values[name] = start + step * offset
                summary.filled += gap
            last = index
