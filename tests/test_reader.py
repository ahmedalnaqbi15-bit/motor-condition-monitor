"""Tests for reading CSV files (R1, R11). Test ids match docs/test_plan.md."""

import pytest

from motor_monitor.reader import CsvReader, DataFileError


def test_t01_reads_two_motors(write_csv):
    """T01 normal: rows are grouped by motor."""
    path = write_csv(
        "2026-12-21 06:00:00,M01,55.0,1.8,6.0\n"
        "2026-12-21 06:00:00,M02,60.0,3.0,6.2\n"
        "2026-12-21 06:01:00,M01,55.1,1.9,6.1\n"
    )
    motors = CsvReader().read(path)
    assert list(motors) == ["M01", "M02"]
    assert len(motors["M01"]) == 2
    assert motors["M02"][0].values == {
        "temperature": 60.0, "vibration": 3.0, "current": 6.2,
    }


def test_t02_missing_file(tmp_path):
    """T02 erroneous: a missing file gives a clear message."""
    with pytest.raises(DataFileError, match="was not found"):
        CsvReader().read(tmp_path / "nofile.csv")


def test_t03_missing_column(write_csv):
    """T03 erroneous: the absent column is named."""
    path = write_csv(
        "2026-12-21 06:00:00,M01,55.0,6.0\n",
        header="timestamp,motor_id,temperature_c,current_a\n",
    )
    with pytest.raises(DataFileError, match="vibration_mm_s"):
        CsvReader().read(path)


@pytest.mark.parametrize("header", ["", "timestamp,motor_id,temperature_c,"
                                    "vibration_mm_s,current_a\n"])
def test_t04_file_without_data(write_csv, header):
    """T04 boundary: an empty file and a file with only a header."""
    with pytest.raises(DataFileError):
        CsvReader().read(write_csv("", header=header))


def test_t05_bad_rows_are_skipped(write_csv):
    """T05 erroneous: rows without a time stamp or motor id are skipped."""
    path = write_csv(
        "not a date,M01,55.0,1.8,6.0\n"
        "2026-12-21 06:01:00,,55.0,1.8,6.0\n"
        "2026-12-21 06:02:00\n"
        "2026-12-21 06:03:00,M01,55.0,1.8,6.0\n"
    )
    assert len(CsvReader().read(path)["M01"]) == 1


def test_t06_binary_file(tmp_path):
    """T06 erroneous: a file that is not text does not cause a crash."""
    path = tmp_path / "photo.csv"
    path.write_bytes(bytes([0x89, 0x50, 0x4E, 0x47, 0xFF, 0xFE, 0x00]))
    with pytest.raises(DataFileError):
        CsvReader().read(path)


@pytest.mark.parametrize("text", ["", "ERR", "nan", "inf"])
def test_t07_text_that_is_not_a_reading(write_csv, text):
    """T07 erroneous: text without a usable number becomes a missing value."""
    path = write_csv(f"2026-12-21 06:00:00,M01,{text},1.8,6.0\n")
    assert CsvReader().read(path)["M01"][0].values["temperature"] is None
