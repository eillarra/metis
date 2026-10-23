"""Tests for the evaluation reminder job."""

from datetime import date, datetime, time, timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from metis.models.emails import EmailLog
from metis.models.stages.internships import Internship
from metis.tasks.evaluations import schedule_evaluation_emails
from metis.utils.dates import is_holiday, is_weekend
from tests._factories import (
    ContactFactory,
    EmailTemplateFactory,
    EvaluationFactory,
    EvaluationFormFactory,
    InternshipFactory,
    MentorFactory,
    PlaceFactory,
    ProgramBlockFactory,
    ProjectFactory,
    ProjectPlaceFactory,
    StudentFactory,
)
from tests._fixtures.forms.evaluations import get_audio_internship_evaluation_form_klinisch


REMINDER_TAG = "_type:evaluation.reminder"
# The default reminder window of an education: the days before the end of the
# evaluation period on which the mentors are reminded.
REMIND_BEFORE = (3, 0)


@pytest.fixture
def project():
    """Return a project with an evaluation form that supports self-evaluations."""
    project = ProjectFactory()
    EvaluationFormFactory(
        project=project,
        has_self_evaluations=True,
        form_definition=get_audio_internship_evaluation_form_klinisch(),
    )
    assert set(project.education.configuration["email_remind_before"]) == set(REMIND_BEFORE)
    return project


@pytest.fixture
def internship(project):
    """Return a definitive internship with an open intermediate evaluation period.

    The internship runs from 2026-04-13 to 2026-08-14, so its intermediate evaluation
    period is open (2026-06-15 to 2026-06-18). The official deadline of that period is
    2026-06-17, but the job compares the moment with the end of the period.
    """
    project_place = ProjectPlaceFactory(project=project, place=PlaceFactory(education=project.education))
    student = StudentFactory(project=project, block=ProgramBlockFactory(program=project.program))
    internship = InternshipFactory(
        project=project,
        period=None,
        student=student,
        project_place=project_place,
        start_date=date(2026, 4, 13),
        end_date=date(2026, 8, 14),
        status=Internship.DEFINITIVE,
    )
    contact = ContactFactory(place=project_place.place, is_mentor=True)
    MentorFactory(internship=internship, user=contact.user)
    return internship


@pytest.fixture
def mentor(internship):
    """Return the mentor of the internship."""
    return internship.mentors.get()


@pytest.fixture
def evaluation_period(internship):
    """Return the open intermediate evaluation period of the internship."""
    return next(period for period in internship.evaluation_periods if period.intermediate == 1)


@pytest.fixture
def job_now(evaluation_period):
    """Return the moment the job runs: a working day inside the reminder window.

    The job reminds the mentors the days before the end of the evaluation period, so
    the moment is derived from that end instead of being hardcoded. Days on a weekend
    or a holiday are skipped, since the job does not remind on those days.
    """
    deadline = timezone.make_aware(datetime.combine(evaluation_period.official_deadline, time.min))

    for days in REMIND_BEFORE:
        moment = (deadline - timedelta(days=days)).replace(hour=8, minute=0)
        if not is_weekend(moment.date()) and not is_holiday(moment.date()):
            return moment

    raise AssertionError("No working day in the reminder window.")


@pytest.fixture
def reminder_template(internship):
    """Return the ``evaluation.reminder`` email template of the internship's education."""
    return EmailTemplateFactory(
        education=internship.education,
        code="evaluation.reminder",
        language=internship.place.default_language,
        subject="Herinnering evaluatie stage {{ internship.id }}",
        body="De evaluatie van deze stage is nog niet ingevuld.",
    )


def _reminder_logs(project):
    """Return the evaluation reminder emails queued for a project.

    SQLite does not support JSON ``contains`` lookups, so iterate over the tags manually.

    :param project: the project the email logs belong to.
    :returns: the list of matching email logs.
    """
    return [log for log in EmailLog.objects.filter(project=project) if REMINDER_TAG in (log.tags or [])]


def _run_job(now):
    """Run the evaluation reminder job at a given moment.

    The job takes the current moment from the timezone module, so that function is
    replaced in the task to control the moment it runs at.

    :param now: the moment the job runs.
    """
    with patch("metis.tasks.evaluations.timezone.localtime", return_value=now):
        schedule_evaluation_emails()


@pytest.mark.django_db
def test_reminder_is_scheduled_when_only_a_self_evaluation_exists(
    internship, project, mentor, reminder_template, job_now
):
    """A student's self-evaluation does not count as a done evaluation for the mentors."""
    EvaluationFactory(
        internship=internship,
        form=internship.evaluation_form,
        intermediate=1,
        is_self_evaluation=True,
    )

    _run_job(job_now)

    logs = _reminder_logs(project)
    assert len(logs) == 1
    assert logs[0].to == [mentor.user.email]
    assert f"internship.id:{internship.id}" in logs[0].tags
    assert "intermediate:1" in logs[0].tags


@pytest.mark.django_db
def test_no_reminder_when_a_mentor_evaluation_exists(internship, project, reminder_template, job_now):
    """A place evaluation for the open period suppresses the mentor reminder."""
    EvaluationFactory(
        internship=internship,
        form=internship.evaluation_form,
        intermediate=1,
        is_self_evaluation=False,
    )
    EvaluationFactory(
        internship=internship,
        form=internship.evaluation_form,
        intermediate=1,
        is_self_evaluation=True,
    )

    with patch("metis.tasks.evaluations.schedule_evaluation_reminder") as mock_reminder:
        _run_job(job_now)

    assert mock_reminder.call_count == 0
    assert _reminder_logs(project) == []


@pytest.mark.django_db
def test_reminder_is_scheduled_when_no_evaluation_exists(internship, project, reminder_template, job_now):
    """Without any evaluation for the open period the mentors are reminded."""
    _run_job(job_now)

    assert len(_reminder_logs(project)) == 1


@pytest.mark.parametrize("is_self_evaluation", [True, False])
@pytest.mark.django_db
def test_reminder_is_scheduled_for_an_evaluation_of_another_period(
    internship, project, reminder_template, job_now, is_self_evaluation
):
    """An evaluation of another evaluation period does not suppress the reminder."""
    EvaluationFactory(
        internship=internship,
        form=internship.evaluation_form,
        intermediate=0,
        is_self_evaluation=is_self_evaluation,
    )

    _run_job(job_now)

    assert len(_reminder_logs(project)) == 1
