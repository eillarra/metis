from datetime import datetime

import pytest
from django.utils import timezone

from metis.models.stages.internships import EvaluationPeriod, get_evaluation_periods


@pytest.mark.parametrize(
    "start_date,end_date,intermediates,expected_periods",
    [
        (
            "2021-01-01",
            "2021-01-31",
            2,
            [
                (1, "2021-01-11 06:00", "2021-01-19 23:59", "2021-01-15"),
                (2, "2021-01-19 06:00", "2021-01-27 23:59", "2021-01-23"),
                (0, "2021-01-27 06:00", "2021-02-04 23:59", "2021-01-31"),
            ],
        ),
        (
            "2021-01-01",
            "2021-01-31",
            1,
            [
                (1, "2021-01-15 06:00", "2021-01-23 23:59", "2021-01-19"),
                (0, "2021-01-27 06:00", "2021-02-04 23:59", "2021-01-31"),
            ],
        ),
        (
            "2021-01-01",
            "2021-01-31",
            0,
            [
                (0, "2021-01-27 06:00", "2021-02-04 23:59", "2021-01-31"),
            ],
        ),
    ],
)
def test_get_evaluation_periods(start_date, end_date, intermediates, expected_periods):
    """Test the get_evaluation_periods function."""
    # convert to datetime
    start_date = datetime.strptime(start_date, "%Y-%m-%d")
    end_date = datetime.strptime(end_date, "%Y-%m-%d")
    # and make aware
    expected_periods = [
        EvaluationPeriod(
            intermediate=intermediate,
            start_at=timezone.make_aware(
                datetime.strptime(start_at, "%Y-%m-%d %H:%M"), timezone=timezone.get_current_timezone()
            ),
            end_at=timezone.make_aware(
                datetime.strptime(end_at, "%Y-%m-%d %H:%M"), timezone=timezone.get_current_timezone()
            ),
            official_deadline=datetime.strptime(deadline, "%Y-%m-%d").date(),
        )
        for intermediate, start_at, end_at, deadline in expected_periods
    ]

    periods = get_evaluation_periods(start_date, end_date, intermediates)
    assert periods == expected_periods


@pytest.mark.parametrize(
    "start_date,end_date,intermediates,breaks,expected_periods",
    [
        (
            "2025-02-10",
            "2025-06-21",
            3,
            [
                {"start_date": "2025-03-24", "end_date": "2025-05-18"},
            ],
            [
                (1, "2025-03-01 06:00", "2025-03-09 23:59", "2025-03-05"),
                (2, "2025-03-19 06:00", "2025-03-27 23:59", "2025-03-23"),
                (3, "2025-05-31 06:00", "2025-06-08 23:59", "2025-06-04"),
                (0, "2025-06-17 06:00", "2025-06-25 23:59", "2025-06-21"),
            ],
        ),
    ],
)
def test_get_evaluation_periods_with_breaks(start_date, end_date, intermediates, breaks, expected_periods):
    """Test the get_evaluation_periods function with breaks."""
    # convert to datetime
    start_date = datetime.strptime(start_date, "%Y-%m-%d")
    end_date = datetime.strptime(end_date, "%Y-%m-%d")
    # and make aware
    expected_periods = [
        EvaluationPeriod(
            intermediate=intermediate,
            start_at=timezone.make_aware(
                datetime.strptime(start_at, "%Y-%m-%d %H:%M"), timezone=timezone.get_current_timezone()
            ),
            end_at=timezone.make_aware(
                datetime.strptime(end_at, "%Y-%m-%d %H:%M"), timezone=timezone.get_current_timezone()
            ),
            official_deadline=datetime.strptime(deadline, "%Y-%m-%d").date(),
        )
        for intermediate, start_at, end_at, deadline in expected_periods
    ]

    periods = get_evaluation_periods(start_date, end_date, intermediates, breaks)
    assert periods == expected_periods
