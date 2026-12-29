"""Helpers shared by all tests."""

from datetime import datetime, timedelta

import pytest

from motor_monitor.models import Reading

START = datetime(2026, 12, 21, 6, 0)
HEADER = "timestamp,motor_id,temperature_c,vibration_mm_s,current_a\n"


@pytest.fixture
def make_readings():
    """Return a function that builds one reading per minute."""

    def build(temperatures, vibration=2.0, current=6.0):
        return [
            Reading(
                START + timedelta(minutes=minute),
                "M01",
                {"temperature": value, "vibration": vibration, "current": current},
            )
            for minute, value in enumerate(temperatures)
        ]

    return build


@pytest.fixture
def make_points():
    """Return a function that builds (time, value) points one minute apart."""

    def build(values):
        return [
            (START + timedelta(minutes=minute), value)
            for minute, value in enumerate(values)
        ]

    return build


@pytest.fixture
def write_csv(tmp_path):
    """Return a function that writes a CSV file and returns its path."""

    def write(text, name="data.csv", header=HEADER):
        path = tmp_path / name
        path.write_text(header + text, encoding="utf-8")
        return path

    return write
