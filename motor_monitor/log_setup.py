"""Send log messages to a file (R5)."""

import logging
from pathlib import Path


def start_logging(folder="logs"):
    """Write messages from this package to monitor.log. Return the file path."""
    path = Path(folder) / "monitor.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(path, encoding="utf-8")
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    )
    package_logger = logging.getLogger("motor_monitor")
    for old_handler in list(package_logger.handlers):
        package_logger.removeHandler(old_handler)
        old_handler.close()
    package_logger.addHandler(handler)
    package_logger.setLevel(logging.INFO)
    package_logger.propagate = False
    return path
