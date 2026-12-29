"""Tests for data cleaning (R2)."""

import pytest

from motor_monitor.cleaner import DataCleaner


def temperatures(readings):
    """Return the temperature of each reading."""
    return [reading.values["temperature"] for reading in readings]


def test_t08_good_data_is_unchanged(make_readings):
    """T08 normal: good data passes through."""
    cleaned, summary = DataCleaner().clean(make_readings([55.0, 56.0, 57.0]))
    assert temperatures(cleaned) == [55.0, 56.0, 57.0]
    assert (summary.duplicates, summary.missing, summary.impossible) == (0, 0, 0)


def test_t09_duplicate_time_stamps(make_readings):
    """T09 erroneous: the first of two equal time stamps is kept."""
    readings = make_readings([55.0, 56.0])
    readings[1].timestamp = readings[0].timestamp
    cleaned, summary = DataCleaner().clean(readings)
    assert temperatures(cleaned) == [55.0]
    assert summary.duplicates == 1


@pytest.mark.parametrize("value, impossible", [
    (-20.0, 0), (200.0, 0), (-20.1, 1), (200.1, 1), (-999.0, 1),
])
def test_t10_possible_range(make_readings, value, impossible):
    """T10 boundary: the ends of the range are valid, values beyond are not."""
    _, summary = DataCleaner().clean(make_readings([50.0, value, 50.0]))
    assert summary.impossible == impossible


def test_t11_short_gap_is_interpolated(make_readings):
    """T11 normal: a short gap is filled on a straight line."""
    cleaned, summary = DataCleaner().clean(make_readings([50.0, None, None, 56.0]))
    assert temperatures(cleaned) == pytest.approx([50.0, 52.0, 54.0, 56.0])
    assert (summary.missing, summary.filled) == (2, 2)


@pytest.mark.parametrize("gap, filled", [(5, 5), (6, 0)])
def test_t12_gap_limit(make_readings, gap, filled):
    """T12 boundary: a gap of five is filled, a gap of six is not."""
    values = [50.0] + [None] * gap + [50.0]
    _, summary = DataCleaner(max_gap=5).clean(make_readings(values))
    assert summary.filled == filled


def test_t13_gaps_at_the_ends_stay_empty(make_readings):
    """T13 boundary: there is nothing to interpolate from at the ends."""
    cleaned, _ = DataCleaner().clean(make_readings([None, 50.0, None]))
    assert temperatures(cleaned) == [None, 50.0, None]


def test_t14_rows_out_of_order(make_readings):
    """T14 erroneous: rows are returned in time order."""
    readings = make_readings([50.0, 51.0, 52.0])
    cleaned, _ = DataCleaner().clean(readings[::-1])
    assert temperatures(cleaned) == [50.0, 51.0, 52.0]
