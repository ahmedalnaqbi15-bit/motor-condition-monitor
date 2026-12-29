"""Write the results as text, CSV and charts (R6)."""

import csv
from abc import ABC, abstractmethod
from pathlib import Path

import matplotlib
from matplotlib.dates import DateFormatter
from matplotlib.figure import Figure

from motor_monitor.models import Status
from motor_monitor.sensors import SENSORS

matplotlib.use("Agg")

LINE_COLOUR = "#2a78d6"
WARNING_COLOUR = "#b87700"
ALARM_COLOUR = "#d03b3b"


def format_summary(results, config):
    """Return the summary table as text. Used by the menu and the text report."""
    lines = []
    for result in results:
        lines.append(f"Motor {result.motor_id}: {result.status.name}")
        lines.append(
            f"  {'sensor':<12}{'min':>8}{'max':>8}{'mean':>8}{'std':>7}"
            f"{'trend/h':>9}{'warn':>7}{'alarm':>7}  status"
        )
        for sensor in SENSORS:
            lines.append(_sensor_line(result, sensor, config))
        lines.extend(_notes(result))
        lines.append("")
    return "\n".join(lines)


def _sensor_line(result, sensor, config):
    """Return the table row for one sensor."""
    outcome = result.sensors[sensor.name]
    values = outcome.statistics
    if values is None:
        return f"  {sensor.name:<12}no usable data{'':>38}  {outcome.status.name}"
    limit = config.limit_for(sensor.name, result.motor_id)
    return (
        f"  {sensor.name:<12}{values.minimum:>8.2f}{values.maximum:>8.2f}"
        f"{values.mean:>8.2f}{values.std_dev:>7.2f}{values.trend_per_hour:>+9.2f}"
        f"{limit.warning:>7.1f}{limit.alarm:>7.1f}  {outcome.status.name}"
    )


def _notes(result):
    """Return lines about alarms, predictions and cleaning."""
    notes = []
    for sensor in SENSORS:
        outcome = result.sensors[sensor.name]
        alarms = [event for event in outcome.events if event.level == Status.ALARM]
        if alarms:
            peak = max(event.peak for event in alarms)
            notes.append(
                f"  ! {sensor.name} alarm first at {alarms[0].start:%d %b %H:%M}, "
                f"peak {peak:.2f} {sensor.unit}"
            )
        elif outcome.hours_to_alarm is not None:
            notes.append(
                f"  > {sensor.name} may reach the alarm limit in about "
                f"{outcome.hours_to_alarm:.1f} h if the trend continues"
            )
    cleaning = result.cleaning
    notes.append(
        f"  cleaning: {cleaning.rows_read} rows, {cleaning.duplicates} duplicate, "
        f"{cleaning.missing} missing, {cleaning.impossible} impossible, "
        f"{cleaning.filled} filled"
    )
    return notes


class ReportWriter(ABC):
    """Common interface of all report types."""

    def __init__(self, folder):
        self.folder = Path(folder)

    @abstractmethod
    def write(self, results, config):
        """Write the report and return a list of the files created."""


class TextReportWriter(ReportWriter):
    """Writes summary.txt."""

    def write(self, results, config):
        """Write the summary table with a count of motors in each status."""
        counts = ", ".join(
            f"{sum(result.status == status for result in results)} {status.name}"
            for status in reversed(Status)
        )
        path = self.folder / "summary.txt"
        path.write_text(
            f"MOTOR CONDITION REPORT\n{counts}\n\n{format_summary(results, config)}",
            encoding="utf-8",
        )
        return [path]


class CsvReportWriter(ReportWriter):
    """Writes summary.csv, one row for each motor and sensor."""

    HEADER = (
        "motor_id", "sensor", "unit", "count", "min", "max", "mean", "std_dev",
        "trend_per_hour", "status", "events", "hours_to_alarm",
    )

    def write(self, results, config):
        """Write the statistics in a form that opens in a spreadsheet."""
        path = self.folder / "summary.csv"
        with path.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(self.HEADER)
            for result in results:
                for sensor in SENSORS:
                    writer.writerow(self._row(result, sensor))
        return [path]

    @staticmethod
    def _row(result, sensor):
        """Return the cells for one sensor."""
        outcome = result.sensors[sensor.name]
        values = outcome.statistics
        numbers = [0, "", "", "", "", ""]
        if values is not None:
            numbers = [
                values.count, values.minimum, values.maximum, round(values.mean, 3),
                round(values.std_dev, 3), round(values.trend_per_hour, 3),
            ]
        hours = outcome.hours_to_alarm
        return [
            result.motor_id, sensor.name, sensor.unit, *numbers, outcome.status.name,
            len(outcome.events), "" if hours is None else round(hours, 2),
        ]


class ChartReportWriter(ReportWriter):
    """Writes one PNG chart for each motor."""

    def write(self, results, config):
        """Draw the readings of every motor with the alarm limits."""
        return [self._draw(result, config) for result in results]

    def _draw(self, result, config):
        """Draw one panel for each sensor, on a shared time axis."""
        figure = Figure(figsize=(9, 7), layout="constrained")
        panels = figure.subplots(len(SENSORS), 1, sharex=True)
        figure.suptitle(f"Motor {result.motor_id}: {result.status.name}",
                        x=0.01, ha="left", fontsize=14, fontweight="bold")
        times = [reading.timestamp for reading in result.readings]
        for panel, sensor in zip(panels, SENSORS):
            values = [
                float("nan") if reading.values[sensor.name] is None
                else reading.values[sensor.name]
                for reading in result.readings
            ]
            limit = config.limit_for(sensor.name, result.motor_id)
            panel.plot(times, values, color=LINE_COLOUR, linewidth=1.5)
            self._draw_limit(panel, limit.warning, "Warning", WARNING_COLOUR, "--")
            self._draw_limit(panel, limit.alarm, "Alarm", ALARM_COLOUR, "-")
            status = result.sensors[sensor.name].status.name
            panel.set_title(f"{sensor.name.capitalize()} ({sensor.unit}): {status}",
                            loc="left", fontsize=11)
            panel.margins(x=0.01, y=0.15)
            panel.grid(axis="y", color="#e5e4e0", linewidth=0.8)
            panel.spines[["top", "right"]].set_visible(False)
        panels[-1].xaxis.set_major_formatter(DateFormatter("%d %b\n%H:%M"))
        path = self.folder / f"motor_{safe_name(result.motor_id)}.png"
        figure.savefig(path, dpi=130)
        return path

    @staticmethod
    def _draw_limit(panel, value, label, colour, style):
        """Draw a horizontal limit line with its name at the right-hand end."""
        panel.axhline(value, color=colour, linewidth=1.2, linestyle=style)
        panel.annotate(f"{label} {value:g}", xy=(1.005, value),
                       xycoords=("axes fraction", "data"), va="center", fontsize=9)


def safe_name(motor_id):
    """Return a motor id with only characters that are safe in a file name."""
    return "".join(char if char.isalnum() or char in "-_" else "_"
                   for char in motor_id)


def write_all_reports(results, config, folder="reports"):
    """Write every type of report. Return the files created."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    files = []
    for writer in (TextReportWriter, CsvReportWriter, ChartReportWriter):
        files.extend(writer(folder).write(results, config))
    return files
