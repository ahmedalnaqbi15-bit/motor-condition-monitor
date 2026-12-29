"""Tests for alarm limits and the configuration file (R4, R9, R10)."""

import pytest

from motor_monitor.config import ConfigError, Limit, MonitorConfig


def test_t24_limits_survive_save_and_load(tmp_path):
    """T24 normal: saved settings are the same after loading."""
    config = MonitorConfig()
    config.set_limit("temperature", 65.0, 75.0)
    config.set_rated_current("M06", 12.0)
    config.save(tmp_path / "limits.json")
    assert MonitorConfig.load(tmp_path / "limits.json") == config


@pytest.mark.parametrize("warning, alarm", [
    (80.0, 80.0), (90.0, 80.0), (0, 80.0), (-5.0, 80.0),
    (float("nan"), 80.0), (70.0, float("inf")), ("70", 80.0), (True, 80.0),
])
def test_t25_invalid_limits(warning, alarm):
    """T25 erroneous: limits that make no sense are rejected."""
    with pytest.raises(ConfigError):
        Limit(warning, alarm)


def test_t26_rated_current_belongs_to_one_motor():
    """T26 normal: only the named motor gets the special limit."""
    config = MonitorConfig()
    config.set_rated_current("M06", 12.0)
    assert config.limit_for("current", "M06") == Limit(10.8, 12.0)
    assert config.limit_for("current", "M01") == Limit(7.2, 8.0)
    assert config.limit_for("temperature", "M06") == Limit(70.0, 80.0)


@pytest.mark.parametrize("text", [
    "not json", "[]", '{"limits": {"temperature": {"warning": 70}}}',
    '{"limits": {"pressure": {"warning": 1, "alarm": 2}}}',
    '{"min_consecutive": 0}', '{"rated_currents": {"M06": "twelve"}}',
])
def test_t27_invalid_file(tmp_path, text):
    """T27 erroneous: a damaged configuration file gives a clear error."""
    path = tmp_path / "limits.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError):
        MonitorConfig.load(path)


def test_t28_missing_file(tmp_path):
    """T28 erroneous: a missing configuration file gives a clear error."""
    with pytest.raises(ConfigError, match="cannot read"):
        MonitorConfig.load(tmp_path / "none.json")
