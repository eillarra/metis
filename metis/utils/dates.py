import re
from datetime import date, datetime, time, timedelta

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


def get_time_difference(time1: time | str, time2: time | str) -> int:
    """Get the time difference as a timedelta between two times.

    Time 1 should be before than time 2.

    :param time1: The first time.
    :param time2: The second time.
    :returns: The difference as the minutes between the two times.
    :raises ValueError: If time1 is later than time2.
    """
    if isinstance(time1, str):
        time1 = time.fromisoformat(time1)
    if isinstance(time2, str):
        time2 = time.fromisoformat(time2)

    if time1 > time2:
        raise ValueError("Time 1 should be lower than time 2.")

    return abs(time_to_minutes(time1) - time_to_minutes(time2))


def sum_times(times: list[time | str]) -> int:
    """Sum a list of times.

    :param times: The list of times to sum.
    :returns: The sum of the given times, in minutes.
    """
    return sum(time_to_minutes(t) for t in times)


def minutes_to_duration(minutes: int) -> timedelta:
    """Convert a total number of minutes to a timedelta object.

    :param minutes: The total number of minutes.
    :returns: The timedelta object.
    """
    return timedelta(minutes=minutes)


def minutes_to_time(minutes: int) -> time:
    """Convert a total number of minutes to a time object.

    :param minutes: The total number of minutes.
    :returns: The time object.
    """
    hours, minutes = divmod(minutes, 60)
    return time(hours, minutes)


def minutes_from_hm(hm: str) -> int:
    """Convert a string of hours and minutes to a total number of minutes.

    :param hs: The string representation of hours and minutes.
    :returns: The total number of minutes.
    :raises ValueError: If the string is not in the correct format.
    """
    if not re.match(r"^\d+:\d{2}$", hm):
        raise ValueError("The string should be in the format 'h:mm'.")

    hours, minutes = map(int, hm.split(":"))
    return hours * 60 + minutes


def minutes_to_hm(minutes: int, default: str = "0:00") -> str:
    """Convert a total number of minutes to a string of hours and minutes.

    :param minutes: The total number of minutes.
    :param default: The default string to return if minutes is 0.
    :returns: The string representation of hours and minutes.
    """
    if minutes == 0:
        return default

    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}"


def time_to_minutes(the_time: time | str) -> int:
    """Convert a time to total minutes.

    :param the_time: The time to convert.
    :returns: The total minutes.
    """
    if isinstance(the_time, str):
        if the_time == "24:00":
            return 24 * 60
        try:
            the_time = time.fromisoformat(the_time)
        except ValueError:
            return minutes_from_hm(the_time)

    return the_time.hour * 60 + the_time.minute
