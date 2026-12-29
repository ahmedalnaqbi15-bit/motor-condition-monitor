"""Tests for statistics, classification and prediction (R3, R4, R8, R12)."""

import pytest

from motor_monitor.analyser import (
    analyse_sensor, calculate_statistics, estimate_hours_to_alarm,
)
from motor_monitor.config import Limit
from motor_monitor.models import Status

TEMPERATURE = Limit(70.0, 80.0)


def temperature_status(readings):
    """Classify readings with the default temperature limits."""
    return analyse_sensor(readings, "temperature", TEMPERATURE, 3).status


def test_t15_statistics_match_hand_calculation(make_points):
    """T15 normal: 2, 4, 6, 8 at one minute intervals, worked out by hand."""
    result = calculate_statistics(make_points([2.0, 4.0, 6.0, 8.0]))
    assert (result.count, result.minimum, result.maximum) == (4, 2.0, 8.0)
    assert result.mean == pytest.approx(5.0)
    assert result.std_dev == pytest.approx(2.581989)
    assert result.trend_per_hour == pytest.approx(120.0)


def test_t16_statistics_of_one_reading(make_points):
    """T16 boundary: one reading has no spread and no trend."""
    result = calculate_statistics(make_points([5.0]))
    assert (result.mean, result.std_dev, result.trend_per_hour) == (5.0, 0.0, 0.0)


@pytest.mark.parametrize("value, expected", [
    (60.0, Status.NORMAL),
    (70.0, Status.NORMAL),
    (70.1, Status.WARNING),
    (80.0, Status.WARNING),
    (80.1, Status.ALARM),
])
def test_t17_status_at_the_limits(make_readings, value, expected):
    """T17 boundary: a reading must be above a limit, not equal to it."""
    assert temperature_status(make_readings([value] * 5)) == expected


@pytest.mark.parametrize("count, expected", [
    (1, Status.WARNING), (2, Status.WARNING), (3, Status.ALARM),
])
def test_t18_consecutive_readings(make_readings, count, expected):
    """T18 boundary: three readings in a row are needed for an alarm."""
    values = [60.0] * 5 + [85.0] * count + [60.0] * 5
    assert temperature_status(make_readings(values)) == expected


def test_t19_alarm_at_the_end_of_the_file(make_readings):
    """T19 boundary: the motor is still in alarm when the data stops."""
    values = [60.0] * 5 + [85.0] * 4
    assert temperature_status(make_readings(values)) == Status.ALARM


def test_t20_event_details(make_readings):
    """T20 normal: an event holds its start, end, length and peak."""
    readings = make_readings([60.0, 81.0, 85.0, 82.0, 60.0])
    events = analyse_sensor(readings, "temperature", TEMPERATURE, 3).events
    alarm = [event for event in events if event.level == Status.ALARM][0]
    assert (alarm.start, alarm.end) == (readings[1].timestamp, readings[3].timestamp)
    assert (alarm.count, alarm.peak) == (3, 85.0)


def test_t21_sensor_without_data_is_not_normal(make_readings):
    """T21 erroneous: a dead sensor must not be reported as a healthy motor."""
    result = analyse_sensor(make_readings([None] * 5), "temperature", TEMPERATURE, 3)
    assert result.status == Status.WARNING
    assert result.statistics is None


def test_t22_time_to_alarm(make_points):
    """T22 normal: 60 °C rising 1 °C per minute reaches 80 °C after 20 minutes."""
    points = make_points([float(value) for value in range(50, 61)])
    assert estimate_hours_to_alarm(points, 80.0) == pytest.approx(20 / 60)


@pytest.mark.parametrize("values", [
    [60.0] * 10,
    [60.0, 59.0, 58.0, 57.0],
    [60.0, 65.0, 58.0, 66.0, 57.0, 64.0],
    [78.0, 80.0, 82.0, 84.0],
    [60.0, 61.0],
])
def test_t23_no_estimate(make_points, values):
    """T23 boundary: flat, falling, scattered, past the limit, too few."""
    assert estimate_hours_to_alarm(make_points(values), 80.0) is None
