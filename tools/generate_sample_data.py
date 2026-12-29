"""Create the simulated sensor files used to develop and test the program.

The data is simulated, not recorded from real motors. A fixed random seed is
used so that the same files are produced every time.

Usage: python tools/generate_sample_data.py
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
HEADER = ["timestamp", "motor_id", "temperature_c", "vibration_mm_s", "current_a"]
SHIFT_START = datetime(2026, 12, 21, 6, 0)
SHIFT_MINUTES = 480


def simulate_motor(motor_id, temperature, vibration, current):
    """Return one shift of rows for a motor.

    Each sensor is described by (start value, end value, noise).
    """
    rows = []
    for minute in range(SHIFT_MINUTES):
        progress = minute / (SHIFT_MINUTES - 1)
        values = []
        for start, end, noise in (temperature, vibration, current):
            value = start + (end - start) * progress + random.gauss(0, noise)
            values.append(f"{max(value, 0):.2f}")
        time_stamp = SHIFT_START + timedelta(minutes=minute)
        rows.append([time_stamp.isoformat(sep=" "), motor_id, *values])
    return rows


def add_faults(rows):
    """Damage some rows in the ways that are common in logger exports."""
    rows[40][2] = ""            # missing temperature
    rows[41][2] = ""
    rows[100][3] = "-999"       # logger error code
    rows[150][2] = "850.0"      # impossible temperature
    rows[200][4] = "ERR"        # text instead of a number
    rows[260][3] = "nan"        # written by some loggers for "no data"
    rows[300][3] = "9.40"       # single vibration spike (real, not a fault)
    for index in range(350, 362):
        rows[index][4] = ""     # 12 minute sensor drop-out
    rows.insert(121, list(rows[120]))   # duplicate time stamp
    rows.insert(121, list(rows[120]))
    return rows


def write_csv(name, rows):
    """Write rows below the standard header."""
    path = DATA_DIR / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(HEADER)
        writer.writerows(rows)
    print(f"{path.name}: {len(rows)} rows")


def main():
    """Generate every sample file."""
    random.seed(4061)
    line1 = []
    line1 += simulate_motor("M01", (54, 56, 0.6), (1.8, 1.9, 0.12), (6.0, 6.1, 0.10))
    line1 += simulate_motor("M02", (60, 74, 0.6), (3.0, 8.4, 0.25), (6.2, 6.5, 0.10))
    line1 += simulate_motor("M03", (66, 85, 0.7), (2.2, 2.6, 0.15), (6.8, 9.1, 0.12))
    line1 += add_faults(
        simulate_motor("M04", (55, 57, 0.6), (2.0, 2.1, 0.12), (5.9, 6.0, 0.10))
    )
    write_csv("line1_shift.csv", line1)

    line2 = []
    line2 += simulate_motor("M05", (61, 73, 0.6), (2.6, 2.9, 0.15), (6.3, 6.6, 0.10))
    line2 += simulate_motor("M06", (57, 58, 0.6), (2.1, 2.2, 0.12), (10.1, 10.3, 0.12))
    write_csv("line2_shift.csv", line2)


if __name__ == "__main__":
    main()
