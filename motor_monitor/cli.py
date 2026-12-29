"""Command-line user interface (R7). It contains no calculations."""

import argparse
import logging
from pathlib import Path

from motor_monitor.config import ConfigError, MonitorConfig
from motor_monitor.log_setup import start_logging
from motor_monitor.monitor import ConditionMonitor
from motor_monitor.reader import DataFileError
from motor_monitor.reports import format_summary, write_all_reports

logger = logging.getLogger(__name__)

MENU = """
MOTOR CONDITION MONITOR
 Files: {files}
 1  Choose data files
 2  Show alarm limits
 3  Change an alarm limit
 4  Set the rated current of a motor
 5  Analyse and write reports
 6  Save limits
 0  Exit"""


class Menu:
    """Text menu for the technician."""

    def __init__(self, config, config_path, data_folder="data",
                 report_folder="reports"):
        self.config = config
        self.config_path = Path(config_path)
        self.data_folder = Path(data_folder)
        self.report_folder = Path(report_folder)
        self.files = []

    def run(self):
        """Show the menu until the user chooses to leave."""
        actions = {
            "1": self.choose_files,
            "2": self.show_limits,
            "3": self.change_limit,
            "4": self.change_rated_current,
            "5": self.analyse,
            "6": self.save_limits,
        }
        while True:
            names = ", ".join(path.name for path in self.files) or "none chosen"
            print(MENU.format(files=names))
            choice = input("Choice: ").strip()
            if choice == "0":
                return
            action = actions.get(choice)
            if action is None:
                print("Please enter a number from 0 to 6.")
                continue
            try:
                action()
            except (ConfigError, DataFileError, OSError) as error:
                logger.error("%s", error)
                print(f"Problem: {error}")

    def choose_files(self):
        """Let the user pick listed files by number, or type a path."""
        listed = sorted(self.data_folder.glob("*.csv"))
        for number, path in enumerate(listed, start=1):
            print(f"  {number}  {path.name}")
        answer = input("Numbers separated by commas, or a file path: ").strip()
        if not answer:
            return
        chosen = []
        for part in answer.split(","):
            part = part.strip()
            if part.isdecimal() and 1 <= int(part) <= len(listed):
                chosen.append(listed[int(part) - 1])
            elif Path(part).is_file():
                chosen.append(Path(part))
            else:
                print(f"'{part}' is not a listed number or a file. Files not changed.")
                return
        self.files = chosen
        print("Files chosen. Enter 5 to analyse them.")

    def show_limits(self):
        """Print the limits in use."""
        for name, limit in self.config.limits.items():
            print(f"  {name:<12} warning above {limit.warning:g}, "
                  f"alarm above {limit.alarm:g}")
        for motor_id, rated in self.config.rated_currents.items():
            print(f"  {motor_id} rated current {rated:g} A")
        print(f"  alarm needs {self.config.min_consecutive} readings in a row")

    def change_limit(self):
        """Ask for new limits for one sensor."""
        name = input(f"Sensor ({', '.join(self.config.limits)}): ").strip().lower()
        if name not in self.config.limits:
            raise ConfigError(f"unknown sensor: {name}")
        self.config.set_limit(name, ask_number("Warning above: "),
                              ask_number("Alarm above: "))
        print("Limit changed.")

    def change_rated_current(self):
        """Ask for the rated current of one motor."""
        motor_id = input("Motor id: ").strip()
        self.config.set_rated_current(motor_id, ask_number("Rated current (A): "))
        print("Rated current changed.")

    def analyse(self):
        """Analyse the chosen files, show the summary and write the reports."""
        if not self.files:
            print("Choose a data file first (menu choice 1).")
            return
        analyse_and_report(self.config, self.files, self.report_folder)

    def save_limits(self):
        """Save the limits so that they are used next time."""
        self.config.save(self.config_path)
        print(f"Limits saved to {self.config_path}")


def ask_number(question):
    """Ask for a number. Raise ConfigError if the answer is not one."""
    answer = input(question).strip()
    try:
        return float(answer)
    except ValueError as error:
        raise ConfigError(f"'{answer}' is not a number") from error


def analyse_and_report(config, files, report_folder):
    """Run the analysis, print the summary and write the report files."""
    results = ConditionMonitor(config).analyse_files(files)
    print()
    print(format_summary(results, config))
    written = write_all_reports(results, config, report_folder)
    print(f"{len(written)} report files written to {report_folder}")


def build_parser():
    """Describe the command-line options."""
    parser = argparse.ArgumentParser(
        prog="motor_monitor",
        description="Analyse motor sensor data. Without files, a menu is shown.",
    )
    parser.add_argument("files", nargs="*", help="CSV files to analyse")
    parser.add_argument("--config", default="config/limits.json",
                        help="limits file (default: %(default)s)")
    parser.add_argument("--reports", default="reports",
                        help="report folder (default: %(default)s)")
    parser.add_argument("--logs", default="logs",
                        help="log folder (default: %(default)s)")
    return parser


def main(arguments=None):
    """Start the program. Return 0 if it worked and 1 if it did not."""
    options = build_parser().parse_args(arguments)
    start_logging(options.logs)
    try:
        config = MonitorConfig()
        if Path(options.config).exists():
            config = MonitorConfig.load(options.config)
        if options.files:
            analyse_and_report(config, options.files, options.reports)
        else:
            Menu(config, options.config, report_folder=options.reports).run()
    except (ConfigError, DataFileError, OSError) as error:
        logger.error("%s", error)
        print(f"Problem: {error}")
        return 1
    except (EOFError, KeyboardInterrupt):
        print()
    return 0
