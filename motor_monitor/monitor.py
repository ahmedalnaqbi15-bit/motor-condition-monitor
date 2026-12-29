"""Run the complete analysis: read, clean, analyse, log."""

import logging

from motor_monitor.analyser import analyse_sensor
from motor_monitor.cleaner import DataCleaner
from motor_monitor.models import MotorResult, Status
from motor_monitor.reader import CsvReader
from motor_monitor.sensors import SENSORS

logger = logging.getLogger(__name__)


class ConditionMonitor:
    """Connects the processing steps. It knows nothing about the user interface."""

    def __init__(self, config):
        self.config = config
        self._reader = CsvReader()

    def analyse_files(self, paths):
        """Return a list of MotorResult, most serious first."""
        motors = {}
        for path in paths:
            for motor_id, readings in self._reader.read(path).items():
                motors.setdefault(motor_id, []).extend(readings)
        results = [self.analyse_motor(*item) for item in motors.items()]
        return sorted(results, key=lambda result: (-result.status, result.motor_id))

    def analyse_motor(self, motor_id, readings):
        """Clean and analyse the readings of one motor."""
        cleaned, summary = DataCleaner(self.config.max_gap).clean(readings)
        outcomes = {
            sensor.name: analyse_sensor(
                cleaned, sensor.name,
                self.config.limit_for(sensor.name, motor_id),
                self.config.min_consecutive,
            )
            for sensor in SENSORS
        }
        result = MotorResult(motor_id, cleaned, summary, outcomes)
        self._log_result(result)
        return result

    @staticmethod
    def _log_result(result):
        """Record every event and the final status (R5)."""
        for name, outcome in result.sensors.items():
            for event in outcome.events:
                level = (logging.ERROR if event.level == Status.ALARM
                         else logging.WARNING)
                logger.log(
                    level, "%s %s %s from %s to %s, %d reading(s), peak %.2f",
                    result.motor_id, name, event.level.name,
                    event.start, event.end, event.count, event.peak,
                )
        logger.info("%s status %s", result.motor_id, result.status.name)
