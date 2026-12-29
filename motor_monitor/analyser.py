"""Statistics, classification and trend prediction (R3, R4, R8, R12)."""

import statistics

from motor_monitor.models import Event, SensorResult, Statistics, Status

MIN_CORRELATION = 0.7
MAX_PREDICTION_HOURS = 24


def hours_since_start(points):
    """Return the time of each point in hours after the first point."""
    start = points[0][0]
    return [(time - start).total_seconds() / 3600 for time, _ in points]


def calculate_statistics(points):
    """Return Statistics for a list of (time, value) points (R3)."""
    values = [value for _, value in points]
    trend = 0.0
    if len(points) > 1:
        trend = statistics.linear_regression(hours_since_start(points), values).slope
    return Statistics(
        count=len(values),
        minimum=min(values),
        maximum=max(values),
        mean=statistics.fmean(values),
        std_dev=statistics.stdev(values) if len(values) > 1 else 0.0,
        trend_per_hour=trend,
    )


def find_runs(points, threshold):
    """Return each unbroken run of points above the threshold."""
    runs = []
    current = []
    for point in points:
        if point[1] > threshold:
            current.append(point)
        elif current:
            runs.append(current)
            current = []
    if current:  # the last run may continue to the end of the data
        runs.append(current)
    return runs


def find_events(points, limit, min_consecutive):
    """Return the warning and alarm events for one sensor (R4, R8).

    A run above the alarm limit that is shorter than min_consecutive is an
    isolated spike. It is reported as a warning, not as an alarm.
    """
    events = []
    for run in find_runs(points, limit.alarm):
        level = Status.ALARM if len(run) >= min_consecutive else Status.WARNING
        events.append(make_event(level, run))
    for run in find_runs(points, limit.warning):
        if len(run) >= min_consecutive:
            events.append(make_event(Status.WARNING, run))
    return sorted(events, key=lambda event: (event.start, event.level))


def make_event(level, run):
    """Describe a run of points as an Event."""
    peak = max(value for _, value in run)
    return Event(level, run[0][0], run[-1][0], len(run), peak)


def estimate_hours_to_alarm(points, alarm):
    """Estimate when a rising trend reaches the alarm limit (R12).

    Returns None if the trend is not rising, is not close to a straight line,
    has reached the limit already, or would take more than MAX_PREDICTION_HOURS.
    """
    if len(points) < 3:
        return None
    hours = hours_since_start(points)
    values = [value for _, value in points]
    line = statistics.linear_regression(hours, values)
    if line.slope <= 0 or statistics.correlation(hours, values) < MIN_CORRELATION:
        return None
    latest = line.intercept + line.slope * hours[-1]
    if latest >= alarm:
        return None
    hours_left = (alarm - latest) / line.slope
    return hours_left if hours_left <= MAX_PREDICTION_HOURS else None


def analyse_sensor(readings, sensor_name, limit, min_consecutive):
    """Return the SensorResult for one sensor on one motor."""
    points = [
        (reading.timestamp, reading.values[sensor_name])
        for reading in readings
        if reading.values[sensor_name] is not None
    ]
    if not points:  # a dead sensor needs attention, so it is not NORMAL
        return SensorResult(Status.WARNING, None)
    events = find_events(points, limit, min_consecutive)
    status = max((event.level for event in events), default=Status.NORMAL)
    return SensorResult(
        status=status,
        statistics=calculate_statistics(points),
        events=events,
        hours_to_alarm=estimate_hours_to_alarm(points, limit.alarm),
    )
