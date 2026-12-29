"""Prototype condition monitor: one script, limits fixed in the code."""
import csv
import statistics
import sys

data = {}
file = open(sys.argv[1])
for row in csv.DictReader(file):
    m = row["motor_id"]
    if m not in data:
        data[m] = {"seen": set(), "t": [], "v": [], "c": []}
    if row["timestamp"] in data[m]["seen"]:
        continue
    data[m]["seen"].add(row["timestamp"])
    try:
        t = float(row["temperature_c"])
        if -20 <= t <= 200:
            data[m]["t"].append(t)
    except ValueError:
        pass
    try:
        v = float(row["vibration_mm_s"])
        if 0 <= v <= 50:
            data[m]["v"].append(v)
    except ValueError:
        pass
    try:
        c = float(row["current_a"])
        if 0 <= c <= 100:
            data[m]["c"].append(c)
    except ValueError:
        pass

for m in data:
    status = "NORMAL"
    t = data[m]["t"]
    v = data[m]["v"]
    c = data[m]["c"]
    if max(t) > 70 or max(v) > 4.5 or max(c) > 7.2:
        status = "WARNING"
    if max(t) > 80 or max(v) > 7.1 or max(c) > 8.0:
        status = "ALARM"
    print(m, status)
    print("  temperature", min(t), max(t), round(statistics.mean(t), 2), round(statistics.stdev(t), 2))
    print("  vibration", min(v), max(v), round(statistics.mean(v), 2), round(statistics.stdev(v), 2))
    print("  current", min(c), max(c), round(statistics.mean(c), 2), round(statistics.stdev(c), 2))
