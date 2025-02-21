from datetime import datetime

import pytest
from django.core.exceptions import ValidationError

from metis.models.stages.internships import InternshipDatePeriod
from metis.utils.factories import (
    InternshipFactory,
    PeriodFactory,
    PlaceFactory,
    PlaceTypeFactory,
    ProjectFactory,
    ProjectPlaceFactory,
    StudentFactory,
)
from metis.utils.fixtures.programs import create_audiology_program


@pytest.fixture
def audiology_program():  # noqa: D103
    program = create_audiology_program()
    hospital = PlaceTypeFactory(name="Hospital", education=program.education)
    PlaceFactory(education=program.education, name="UZ Gent", type=hospital)
    return program


@pytest.fixture
def internship(audiology_program):
    """Return a random internship."""
    education = audiology_program.education
    project = ProjectFactory(education=education)
    block = audiology_program.blocks.first()
    student = StudentFactory(project=project, block=block)
    project_place = ProjectPlaceFactory(project=project, place=education.places.first())
    period = PeriodFactory(project=project, program_internship=block.internships.first())
    discipline = education.disciplines.first()

    return InternshipFactory(
        start_date="2021-01-01",
        end_date="2021-03-31",
        project=student.project,
        student=student,
        period=period,
        project_place=project_place,
        discipline=discipline,
    )


@pytest.mark.django_db
@pytest.mark.parametrize(
    "breaks",
    [
        [
            {"start_date": "2021-01-10", "end_date": "2021-01-15"},
        ],
        [
            {"start_date": "2021-01-10", "end_date": "2021-01-15"},
            {"start_date": "2021-02-10", "end_date": "2021-02-15"},
        ],
    ],
)
def test_valid_breaks(breaks, internship):
    """Test that breaks are valid."""
    internship.breaks = breaks
    internship.clean()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "breaks",
    [
        [
            {"start_date": "2021-01-10", "end_date": "2021-01-05"},
        ],
        [
            {"start_date": "2021-01-10", "end_date": "2021-01-15"},
            {"start_date": "2021-05-10", "end_date": "2021-05-15"},
        ],
    ],
)
def test_invalid_breaks(breaks, internship):
    """Test that breaks are invalid."""
    internship.breaks = breaks
    with pytest.raises(ValidationError):
        internship.clean()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "breaks,expected_dates",
    [
        (
            [],
            [
                {"start_date": "2021-01-01", "end_date": "2021-03-31"},
            ],
        ),
        (
            [
                {"start_date": "2021-01-10", "end_date": "2021-01-15"},
                {"start_date": "2021-02-10", "end_date": "2021-02-15"},
                {"start_date": "2021-02-20", "end_date": "2021-02-25"},
            ],
            [
                {"start_date": "2021-01-01", "end_date": "2021-01-09"},
                {"start_date": "2021-01-16", "end_date": "2021-02-09"},
                {"start_date": "2021-02-16", "end_date": "2021-02-19"},
                {"start_date": "2021-02-26", "end_date": "2021-03-31"},
            ],
        ),
        (
            [
                {"start_date": "2021-01-10", "end_date": "2021-01-15"},
            ],
            [
                {"start_date": "2021-01-01", "end_date": "2021-01-09"},
                {"start_date": "2021-01-16", "end_date": "2021-03-31"},
            ],
        ),
    ],
)
def test_actual_periods(breaks, expected_dates, internship):
    """Test that actual periods are calculated correctly."""
    internship.breaks = breaks
    internship.save()
    internship.refresh_from_db()

    # convert expected_dates to actual dates
    expected_dates = [
        InternshipDatePeriod(
            start_date=datetime.strptime(date["start_date"], "%Y-%m-%d").date(),
            end_date=datetime.strptime(date["end_date"], "%Y-%m-%d").date(),
        )
        for date in expected_dates
    ]

    assert internship.actual_dates == expected_dates
