"""Integration, system and performance tests (R1 to R12, N1, N2, N5)."""

import csv
import time
from pathlib import Path

import pytest

from motor_monitor import cli
from motor_monitor.analyser import estimate_hours_to_alarm
from motor_monitor.config import MonitorConfig
from motor_monitor.models import Status
from motor_monitor.monitor import ConditionMonitor
from motor_monitor.reports import safe_name, write_all_reports

DATA = Path(__file__).resolve().parent.parent / "data"
LINE1 = DATA / "line1_shift.csv"
LINE2 = DATA / "line2_shift.csv"


@pytest.fixture
def config():
    """Return the default settings with the larger motor M06."""
    settings = MonitorConfig()
    settings.set_rated_current("M06", 12.0)
    return settings


@pytest.fixture
def run_menu(tmp_path, monkeypatch, capsys):
    """Return a function that plays a list of answers into the menu."""

    def run(*answers):
        replies = iter(answers)
        monkeypatch.setattr("builtins.input", lambda _: next(replies))
        menu = cli.Menu(MonitorConfig(), tmp_path / "limits.json", DATA,
                        tmp_path / "reports")
        menu.run()
        return menu, capsys.readouterr().out

    return run


def test_t29_all_report_files_are_written(config, tmp_path):
    """T29 integration: text, CSV and one chart for each motor."""
    results = ConditionMonitor(config).analyse_files([LINE2])
    files = write_all_reports(results, config, tmp_path)
    names = {path.name for path in files}
    assert names == {"summary.txt", "summary.csv", "motor_M05.png", "motor_M06.png"}
    assert all(path.stat().st_size > 0 for path in files)


def test_t30_csv_report_matches_the_results(config, tmp_path):
    """T30 integration: the CSV report holds the calculated values."""
    results = ConditionMonitor(config).analyse_files([LINE2])
    write_all_reports(results, config, tmp_path)
    with (tmp_path / "summary.csv").open(encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 6
    first = results[0].sensors["temperature"].statistics
    assert float(rows[0]["mean"]) == pytest.approx(first.mean, abs=0.001)


def test_t31_motor_id_cannot_leave_the_report_folder():
    """T31 erroneous: path characters in a motor id are replaced."""
    assert safe_name("../M01") == "___M01"


def test_t32_one_motor_in_two_files(config, write_csv):
    """T32 integration: readings from two files are joined."""
    first = write_csv("2026-12-21 06:00:00,M01,55,1.8,6.0\n", "a.csv")
    second = write_csv("2026-12-21 06:01:00,M01,57,1.8,6.0\n", "b.csv")
    results = ConditionMonitor(config).analyse_files([second, first])
    assert len(results) == 1
    assert results[0].sensors["temperature"].statistics.mean == 56.0


def test_t33_sample_shift_gives_expected_status(config):
    """T33 system: the faults built into the sample data are found."""
    results = ConditionMonitor(config).analyse_files([LINE1, LINE2])
    assert {result.motor_id: result.status for result in results} == {
        "M01": Status.NORMAL,
        "M02": Status.ALARM,
        "M03": Status.ALARM,
        "M04": Status.WARNING,
        "M05": Status.WARNING,
        "M06": Status.NORMAL,
    }


def test_t34_source_file_is_not_changed(config):
    """T34 system: analysis leaves the CSV file as it was (N5)."""
    before = LINE1.read_bytes()
    ConditionMonitor(config).analyse_files([LINE1])
    assert LINE1.read_bytes() == before


def test_t35_events_are_logged(tmp_path):
    """T35 system: the log holds alarms and cleaning actions."""
    code = cli.main([str(LINE1), "--config", str(tmp_path / "none.json"),
                     "--reports", str(tmp_path / "r"), "--logs", str(tmp_path)])
    text = (tmp_path / "monitor.log").read_text(encoding="utf-8")
    assert code == 0
    assert "M02 vibration ALARM" in text
    assert "M04 impossible temperature 850.0" in text


def test_t36_one_week_in_under_two_seconds(config, make_readings):
    """T36 performance: 10,080 rows for one motor (N1)."""
    readings = make_readings([60.0 + minute % 15 for minute in range(10_080)])
    start = time.perf_counter()
    ConditionMonitor(config).analyse_motor("M01", readings)
    assert time.perf_counter() - start < 2.0


def test_t37_analysis_in_two_menu_choices(run_menu, tmp_path):
    """T37 system: choose a file, then analyse it (R7, N2)."""
    _, output = run_menu("1", "1", "5", "0")
    assert "Enter 5 to analyse" in output
    assert "Motor M02: ALARM" in output
    assert (tmp_path / "reports" / "summary.txt").exists()


@pytest.mark.parametrize("answers, message", [
    (("9", "0"), "number from 0 to 6"),
    (("5", "0"), "Choose a data file first"),
    (("1", "99", "0"), "Files not changed"),
    (("3", "temperature", "hot", "0"), "is not a number"),
    (("3", "temperature", "90", "80", "0"), "below the alarm limit"),
    (("3", "pressure", "0"), "unknown sensor"),
    (("1", str(DATA / "invalid" / "missing_column.csv"), "5", "0"), "no column"),
    (("1", str(DATA / "invalid" / "empty.csv"), "5", "0"), "is empty"),
])
def test_t38_wrong_input_does_not_stop_the_menu(run_menu, answers, message):
    """T38 erroneous: the menu explains the problem and continues."""
    _, output = run_menu(*answers)
    assert message in output


def test_t39_changed_limit_changes_the_result(run_menu):
    """T39 system: M01 becomes ALARM when its limits are lowered."""
    _, output = run_menu("1", "1", "3", "temperature", "40", "50", "5", "0")
    assert "Motor M01: ALARM" in output


def test_t40_saved_limits_are_loaded_again(run_menu, tmp_path):
    """T40 system: limits and rated currents are kept for the next start."""
    run_menu("3", "vibration", "3", "6", "4", "M06", "12", "2", "6", "0")
    config = MonitorConfig.load(tmp_path / "limits.json")
    assert config.limits["vibration"].alarm == 6.0
    assert config.rated_currents == {"M06": 12.0}


def test_t41_wrong_file_on_the_command_line(tmp_path, capsys):
    """T41 erroneous: exit code 1 and a message, not a traceback."""
    code = cli.main(["nofile.csv", "--logs", str(tmp_path)])
    assert code == 1
    assert "was not found" in capsys.readouterr().out


def test_t42_no_estimate_far_beyond_the_data(make_points):
    """T42 boundary: a slow rise must not give a date days ahead."""
    points = make_points([55.0 + minute / 1000 for minute in range(480)])
    assert estimate_hours_to_alarm(points, 80.0) is None


def test_t43_time_zone_in_one_file_only(config, write_csv):
    """T43 erroneous: time stamps with and without a zone can be mixed."""
    path = write_csv("2026-12-21T06:00:00+04:00,M01,55,1.8,6.0\n"
                     "2026-12-21 06:01:00,M01,57,1.8,6.0\n")
    results = ConditionMonitor(config).analyse_files([path])
    assert results[0].cleaning.rows_read == 2
