"""Read sensor data from CSV files (R1, R11)."""

import csv
import logging
from datetime import datetime
from pathlib import Path

from motor_monitor.models import Reading
from motor_monitor.sensors import SENSORS

logger = logging.getLogger(__name__)


class DataFileError(Exception):
    """Raised when a data file cannot be used. The message is for the user."""


class CsvReader:
    """Reads one CSV file and groups the rows by motor."""

    REQUIRED = ("timestamp", "motor_id", *(sensor.column for sensor in SENSORS))

    def read(self, path):
        """Return a dictionary of motor id to list of Reading objects."""
        path = Path(path)
        try:
            with path.open(newline="", encoding="utf-8-sig") as file:
                motors = self._read_rows(csv.DictReader(file), path.name)
        except FileNotFoundError as error:
            raise DataFileError(f"{path} was not found") from error
        except (OSError, UnicodeDecodeError, csv.Error) as error:
            raise DataFileError(f"{path.name} could not be read: {error}") from error
        if not motors:
            raise DataFileError(f"{path.name} contains no usable rows")
        logger.info("Read %s: %d motor(s)", path.name, len(motors))
        return motors

    def _read_rows(self, rows, file_name):
        """Check the header and convert each row."""
        if rows.fieldnames is None:
            raise DataFileError(f"{file_name} is empty")
        absent = [name for name in self.REQUIRED if name not in rows.fieldnames]
        if absent:
            raise DataFileError(f"{file_name} has no column: {', '.join(absent)}")
        motors = {}
        for row in rows:
            reading = self._convert(row)
            if reading is None:
                logger.warning("%s line %d skipped", file_name, rows.line_num)
                continue
            motors.setdefault(reading.motor_id, []).append(reading)
        return motors

    @staticmethod
    def _convert(row):
        """Return a Reading, or None if the row has no time stamp or motor id."""
        motor_id = (row["motor_id"] or "").strip()
        try:
            timestamp = datetime.fromisoformat((row["timestamp"] or "").strip())
            # All loggers use local time, so a time zone suffix is not needed
            timestamp = timestamp.replace(tzinfo=None)
        except ValueError:
            return None
        if not motor_id:
            return None
        values = {sensor.name: sensor.parse(row[sensor.column]) for sensor in SENSORS}
        return Reading(timestamp, motor_id, values)
