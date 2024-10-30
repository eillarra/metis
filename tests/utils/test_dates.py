from datetime import timedelta

import arrow
import pytest

from metis.utils.dates import (
    get_time_difference,
    minutes_from_hm,
    minutes_to_duration,
    minutes_to_hm,
    sum_times,
    time_to_minutes,
)


@pytest.mark.parametrize(
    "time1, time2, expected",
    [
        ("09:00", "10:30", 90),
        ("12:00", "12:00", 0),
        ("00:01", "23:59", 1438),
        ("09:00", "09:00", 0),
        ("08:00", "09:00", 60),
        ("23:59", "23:59", 0),
        ("00:00", "00:00", 0),
    ],
)
@pytest.mark.unit
def test_get_time_difference(time1, time2, expected):
    """Test the get_time_difference function."""
    assert get_time_difference(time1, time2) == expected
    time1 = arrow.get(time1, "HH:mm").time()
    time2 = arrow.get(time2, "HH:mm").time()
    assert get_time_difference(time1, time2) == expected


@pytest.mark.parametrize(
    "time1, time2",
    [
        ("23:59", "00:01"),
        ("09:00", "08:00"),
    ],
)
@pytest.mark.unit
def test_get_time_difference_invalid(time1, time2):
    """Test the get_time_difference function."""
    with pytest.raises(ValueError):
        get_time_difference(time1, time2)

    with pytest.raises(ValueError):
        time1 = arrow.get(time1, "HH:mm").time()
        time2 = arrow.get(time2, "HH:mm").time()
        get_time_difference(time1, time2)


@pytest.mark.parametrize(
    "times, expected",
    [
        ([], 0),
        (["00:00", "00:00", "00:00"], 0),
        (["00:01", "00:01", "00:01"], 3),
        (["10:00", "12:00"], 22 * 60),
        (["00:01", "00:01", "00:01", "00:57"], 60),
        (["13:23", "08:11", "10:01", "03:55"], 34 * 60 + 90),
    ],
)
@pytest.mark.unit
def test_sum_times(times, expected):
    """Test the sum_times function."""
    assert sum_times(times) == expected
    times = [arrow.get(t, "HH:mm").time() for t in times]
    assert sum_times(times) == expected  # type: ignore


@pytest.mark.parametrize(
    "hm",
    [
        "0h:00m",
        "13:0",
        "13:00:00",
    ],
)
@pytest.mark.unit
def test_minutes_from_hm_invalid(hm):
    """Test the minutes_to_hm function."""
    with pytest.raises(ValueError):
        minutes_from_hm(hm)


@pytest.mark.parametrize(
    "minutes, expected",
    [
        (0, "0:00"),
        (1, "0:01"),
        (59, "0:59"),
        (60, "1:00"),
        (61, "1:01"),
        (120, "2:00"),
        (121, "2:01"),
        (1439, "23:59"),
        (1440, "24:00"),
    ],
)
@pytest.mark.unit
def test_minutes_to_hm(minutes, expected):
    """Test the minutes_to_hm function."""
    assert minutes_to_hm(minutes) == expected


@pytest.mark.parametrize(
    "minutes, expected",
    [
        (0, timedelta(minutes=0)),
        (1, timedelta(minutes=1)),
        (59, timedelta(minutes=59)),
        (60, timedelta(hours=1)),
        (61, timedelta(hours=1, minutes=1)),
        (120, timedelta(hours=2)),
        (121, timedelta(hours=2, minutes=1)),
        (1439, timedelta(hours=23, minutes=59)),
        (1440, timedelta(days=1)),
    ],
)
@pytest.mark.unit
def test_minutes_to_duration(minutes, expected):
    """Test the minutes_to_duration function."""
    assert minutes_to_duration(minutes) == expected


@pytest.mark.parametrize(
    "the_time, expected, invalid_time",
    [
        ("00:00", 0, False),
        ("00:01", 1, False),
        ("00:59", 59, False),
        ("01:00", 60, False),
        ("01:01", 61, False),
        ("02:00", 120, False),
        ("02:01", 121, False),
        ("23:59", 1439, False),
        ("24:00", 1440, True),
        ("35:00", 2100, True),
    ],
)
@pytest.mark.unit
def test_time_to_minutes(the_time, expected, invalid_time):
    """Test the time_to_minutes function."""
    assert time_to_minutes(the_time) == expected

    if not invalid_time:
        the_time = arrow.get(the_time, "HH:mm").time()
        assert time_to_minutes(the_time) == expected
