"""Alarm limits and other user settings (R4, R8, R9, R10)."""

import json
import math
from dataclasses import dataclass, field
from pathlib import Path


class ConfigError(ValueError):
    """Raised when a limit or a configuration file is not valid."""


@dataclass(frozen=True)
class Limit:
    """Warning and alarm limits for one sensor."""

    warning: float
    alarm: float

    def __post_init__(self):
        for value in (self.warning, self.alarm):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ConfigError(f"limit must be a number, not {value!r}")
            if not math.isfinite(value):
                raise ConfigError("limit must be a finite number")
        if not 0 < self.warning < self.alarm:
            raise ConfigError(
                "the warning limit must be above 0 and below the alarm limit "
                f"(warning {self.warning}, alarm {self.alarm})"
            )


def default_limits():
    """Return the limits used when no configuration file is given."""
    return {
        "temperature": Limit(70.0, 80.0),
        "vibration": Limit(4.5, 7.1),
        "current": Limit(7.2, 8.0),
    }


@dataclass
class MonitorConfig:
    """All settings that a technician can change."""

    limits: dict = field(default_factory=default_limits)
    rated_currents: dict = field(default_factory=dict)
    min_consecutive: int = 3
    max_gap: int = 5

    CURRENT_WARNING_FRACTION = 0.9

    def set_limit(self, sensor_name, warning, alarm):
        """Change the limits of one sensor."""
        if sensor_name not in self.limits:
            raise ConfigError(f"unknown sensor: {sensor_name}")
        self.limits[sensor_name] = Limit(warning, alarm)

    def set_rated_current(self, motor_id, rated_current):
        """Give one motor its own rated current (R9)."""
        self._current_limit(rated_current)
        self.rated_currents[motor_id] = rated_current

    def limit_for(self, sensor_name, motor_id):
        """Return the limits that apply to one sensor on one motor."""
        if sensor_name == "current" and motor_id in self.rated_currents:
            return self._current_limit(self.rated_currents[motor_id])
        return self.limits[sensor_name]

    def _current_limit(self, rated_current):
        """Build the current limits from a rated current."""
        if not isinstance(rated_current, (int, float)):
            raise ConfigError(f"rated current must be a number, not {rated_current!r}")
        return Limit(
            round(rated_current * self.CURRENT_WARNING_FRACTION, 3), rated_current
        )

    def save(self, path):
        """Write the settings to a JSON file."""
        content = {
            "limits": {
                name: {"warning": limit.warning, "alarm": limit.alarm}
                for name, limit in self.limits.items()
            },
            "rated_currents": self.rated_currents,
            "min_consecutive": self.min_consecutive,
            "max_gap": self.max_gap,
        }
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(content, indent=4) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path):
        """Read settings from a JSON file. Settings left out keep their default."""
        try:
            content = json.loads(Path(path).read_text(encoding="utf-8"))
            config = cls()
            for name, limit in content.get("limits", {}).items():
                config.set_limit(name, limit["warning"], limit["alarm"])
            for motor_id, rated in content.get("rated_currents", {}).items():
                config.set_rated_current(motor_id, rated)
            for name in ("min_consecutive", "max_gap"):
                value = content.get(name, getattr(config, name))
                if not isinstance(value, int) or value < 1:
                    raise ConfigError(f"{name} must be a whole number of 1 or more")
                setattr(config, name, value)
        except OSError as error:
            raise ConfigError(f"cannot read {path}: {error.strerror}") from error
        except (json.JSONDecodeError, KeyError, TypeError, AttributeError) as error:
            raise ConfigError(f"{path} is not a valid configuration file") from error
        return config
