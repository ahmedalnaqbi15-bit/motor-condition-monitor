"""Data structures shared by the other modules."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import IntEnum


class Status(IntEnum):
    """Motor condition. A higher value is more serious, so max() can be used."""

    NORMAL = 0
    WARNING = 1
    ALARM = 2


@dataclass
class Reading:
    """One row of data. A value of None means that the reading is missing."""

    timestamp: datetime
    motor_id: str
    values: dict


@dataclass
class CleaningSummary:
    """Number of corrections made to the data of one motor (R2)."""

    rows_read: int = 0
    duplicates: int = 0
    missing: int = 0
    impossible: int = 0
    filled: int = 0


@dataclass
class Statistics:
    """Descriptive statistics for one sensor (R3)."""

    count: int
    minimum: float
    maximum: float
    mean: float
    std_dev: float
    trend_per_hour: float


@dataclass
class Event:
    """A period in which readings stayed above a limit (R4, R5)."""

    level: Status
    start: datetime
    end: datetime
    count: int
    peak: float


@dataclass
class SensorResult:
    """Analysis of one sensor on one motor."""

    status: Status
    statistics: Statistics | None
    events: list = field(default_factory=list)
    hours_to_alarm: float | None = None


@dataclass
class MotorResult:
    """Analysis of one motor."""

    motor_id: str
    readings: list
    cleaning: CleaningSummary
    sensors: dict

    @property
    def status(self):
        """Return the most serious status of any sensor."""
        return max(result.status for result in self.sensors.values())
