import pytest
from django.core.exceptions import ValidationError

from metis.models.stages.timesheets import Timesheet
from metis.utils.factories import InternshipFactory, MentorFactory, StudentFactory


@pytest.fixture
def internship(db, t_project, now):
    """Return an Internship instance."""
    # now is Arrow UTC instance
    student = StudentFactory.create(project=t_project)
    period = t_project.periods.first()
    project_place = t_project.place_set.first()
    available_disciplines = period.program_internship.get_available_disciplines()
    internship = InternshipFactory.create(
        project=t_project,
        period=period,
        project_place=project_place,
        student=student,
        discipline=available_disciplines.first(),
        start_date=now.date(),
        end_date=now.shift(days=7).date(),
    )
    MentorFactory.create(internship=internship)
    return internship


@pytest.mark.django_db
@pytest.mark.parametrize(
    "shift, start_time_am, end_time_am, start_time_pm, end_time_pm",
    [
        (-1, "08:00", "13:00", "14:00", "17:00"),
        (1, None, None, None, None),
        (1, "08:00", None, None, None),
        (1, None, "13:00", None, None),
        (1, None, None, "14:00", None),
        (1, None, None, None, "17:00"),
        (1, "08:00", "08:00", None, None),
        (1, "13:00", "08:00", None, None),
        (1, "08:00", "13:00", "14:00", "14:00"),
        (1, "08:00", "13:00", "17:00", "14:00"),
        (1, "08:00", "14:00", "13:00", "17:00"),
        (1, "08:00", "13:00", "13:05", "17:00"),  # minimum 30 minutes pause
    ],
)
def test_invalid_data(now, internship, shift, start_time_am, end_time_am, start_time_pm, end_time_pm):  # noqa: D103
    timesheet = Timesheet(
        internship=internship,
        date=now.shift(days=shift).date(),
        start_time_am=start_time_am,
        end_time_am=end_time_am,
        start_time_pm=start_time_pm,
        end_time_pm=end_time_pm,
    )

    with pytest.raises(ValidationError):
        timesheet.clean()
