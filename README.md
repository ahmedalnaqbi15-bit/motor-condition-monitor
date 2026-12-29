# Motor condition monitor

Reads temperature, vibration and current data for conveyor motors from CSV files,
cleans it, compares it with alarm limits and reports each motor as NORMAL, WARNING
or ALARM. Written for Unit 4061, Programming for Engineers.

## Run

Python 3.10 or later is needed.

```
pip install -r requirements.txt
python -m motor_monitor                          # menu
python -m motor_monitor data/line1_shift.csv     # no menu, for scheduled runs
```

Reports are written to `reports/` and the log to `logs/monitor.log`.

## Data format

`timestamp,motor_id,temperature_c,vibration_mm_s,current_a`, one row per motor per
minute. The files in `data/` are simulated by `tools/generate_sample_data.py`; they
were not recorded from real motors.

## Limits

`config/limits.json` holds the warning and alarm limits, the rated current of motors
that differ from the default, `min_consecutive` (readings in a row needed for an
alarm) and `max_gap` (longest gap that is filled). Change it from the menu.

## Test

```
pip install -r requirements-dev.txt
pytest --cov
flake8
```

## Structure

| File | Task |
|------|------|
| `reader.py` | read CSV files |
| `cleaner.py` | remove duplicates and impossible values, fill short gaps |
| `sensors.py` | column, unit and possible range of each sensor |
| `analyser.py` | statistics, events, status, time to alarm |
| `config.py` | limits and settings |
| `reports.py` | text, CSV and chart reports |
| `monitor.py` | connects the steps |
| `cli.py` | menu and command line |

Requirements, design diagrams, test plan and test logs are in `docs/`. The first
version of the program is in `docs/prototype/`. `CHANGELOG.md` lists every change.

## Use of AI

The code, tests, sample data and documentation were developed with a generative AI
coding assistant.
