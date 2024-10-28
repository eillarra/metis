from datetime import date, datetime, time

import holidays


def is_holiday(date: date, country_code: str = "BE") -> bool:
    """Check if a given date is a holiday in a given country.

    :param date: The date to check.
    :param country_code: The country code to check. Defaults to Belgium.
    :returns: A boolean indicating whether or not the given date is a holiday in the given country.
    """
    return date in holidays.country_holidays(country_code, years=date.year)


def is_weekend(date: date) -> bool:
    """Check if a given date is in the weekend.

    :param date: The date to check.
    :returns: A boolean indicating whether or not the given date is in the weekend.
    """
    return date.weekday() in [5, 6]


def remind_deadline(moment: datetime, deadline: datetime, remind_before: list[int] | None = None) -> bool:
    """For a given moment, determine if a deadline should be reminded.

    To determine if a deadline should be reminded, we check if the deadline is today or yesterday, or if the deadline
    is within the remind_before window. If the deadline is within the remind_before window, we only remind if we are
    not on a holiday or weekend.

    :param moment: The moment to check.
    :param deadline: The deadline to check.
    :param remind_before: The number of days before the deadline to remind. Defaults to [0, 3].
    :returns: A boolean indicating whether or not the deadline should be reminded.
    """
    moment = moment.astimezone()
    deadline = deadline.astimezone()

    if moment >= deadline:
        return False

    if remind_before is None:
        remind_before = [0, 3]

    remind_before.sort(reverse=True)
    date = moment.date()
    deadline_date = deadline.date()

    if (deadline_date - date).days == 0:
        return True

    return (deadline_date - date).days in remind_before and not (is_weekend(date) or is_holiday(date))


def get_minutes_difference(time1: time, time2: time) -> int:
    """Get the difference in minutes between two times.

    :param time1: The first time.
    :param time2: The second time.
    :returns: The difference in minutes between the two times.
    """
    diff = get_time_difference(time1, time2)
    return diff.hour * 60 + diff.minute


def get_time_difference(time1: time | str, time2: time | str) -> time:
    """Get the time difference between two times.

    :param time1: The first time.
    :param time2: The second time.
    :returns: The time difference between the two times.
    """
    if isinstance(time1, str):
        time1 = time.fromisoformat(time1)

    if isinstance(time2, str):
        time2 = time.fromisoformat(time2)

    diff = datetime.combine(date.today(), time2) - datetime.combine(date.today(), time1)
    return time(diff.seconds // 3600, (diff.seconds // 60) % 60)


def convert_time_to_minutes(the_time: time | str) -> float:
    """Convert a time range to total minutes.

    :param time: The start time.
    :returns: The total minutes between the start and end time.
    """
    fmt = "%H:%M"

    if isinstance(the_time, time):
        the_time = the_time.strftime(fmt)

    the_time_dt = datetime.strptime(the_time, fmt)
    return the_time_dt.hour * 60 + the_time_dt.minute


def convert_time_range_to_minutes(start: time | str, end: time | str) -> float:
    """Convert a time range to total minutes.

    :param start: The start time.
    :param end: The end time.
    :returns: The total minutes between the start and end time.
    """
    fmt = "%H:%M"

    if isinstance(start, time):
        start = start.strftime(fmt)

    if isinstance(end, time):
        end = end.strftime(fmt)

    start_dt = datetime.strptime(start, fmt)
    end_dt = datetime.strptime(end, fmt)
    return (end_dt - start_dt).total_seconds() / 60


def hours_to_hm(hours: float, default: str = "0:00") -> str:
    """Convert a float of hours to a string of hours and minutes."""
    if hours == 0:
        return default

    hours_int = int(hours)
    minutes = int((hours - hours_int) * 60)

    return f"{hours_int}:{minutes:02d}"


def sum_times(times: list[time]) -> tuple[int, int]:
    """Sum a list of times.

    :param times: The list of times to sum.
    :returns: The sum of the given times, as a tuple of hours and minutes.
    """
    hours = 0
    minutes = 0

    for t in times:
        minutes += t.minute
        hours += t.hour

    hours += minutes // 60
    minutes = minutes % 60

    return hours, minutes
