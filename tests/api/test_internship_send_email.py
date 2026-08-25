from http import HTTPStatus as status

import pytest
from django.urls import reverse

from metis.models import EmailLog
from tests._factories import ContactFactory, EmailTemplateFactory, InternshipFactory, StudentFactory


@pytest.fixture
def internship(db, t_project):
    """Return an Internship instance attached to the sample project."""
    student = StudentFactory.create(project=t_project)
    period = t_project.periods.first()
    project_place = t_project.place_set.first()
    available_disciplines = period.program_internship.get_available_disciplines()
    return InternshipFactory.create(
        project=t_project,
        period=period,
        project_place=project_place,
        student=student,
        discipline=available_disciplines.first(),
    )


@pytest.fixture
def approve_template(t_education):
    """Create the ``internship.approve`` email template for the sample education."""
    return EmailTemplateFactory(
        education=t_education,
        code="internship.approve",
        language="nl",
        subject="Goedkeuring stage {{ internship.id }}",
        body="Beste, de stage is goedgekeurd.",
    )


@pytest.fixture
def definitive_template(t_education):
    """Create the ``internship.definitive`` email template for the sample education."""
    return EmailTemplateFactory(
        education=t_education,
        code="internship.definitive",
        language="nl",
        subject="Definitieve stage {{ internship.id }}",
        body="Beste, de stage is definitief.",
    )


def _send_email_url(education_id, project_id, internship_id):
    return reverse("v1:project-internship-send-email", args=[education_id, project_id, internship_id])


def _has_email_log(project, type_tag: str) -> bool:
    """Return True when an EmailLog for ``project`` carries the given ``_type:`` tag.

    SQLite does not support the JSON ``contains`` lookup, so tags are inspected in Python.
    """
    return any(type_tag in (log.tags or []) for log in EmailLog.objects.filter(project=project).only("tags"))


@pytest.mark.api
class TestSendEmailNoAdmin:
    """Place-directed emails must return a clean 400 when the place has no admin."""

    def test_approve_without_admin_returns_400(self, api_client, t_office_member, t_education, internship):
        """The ``internship.approve`` code returns 400 (not 500) when no admin exists."""
        api_client.force_authenticate(user=t_office_member)
        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.approve"})

        assert response.status_code == status.BAD_REQUEST
        assert response.data["detail"]
        assert not EmailLog.objects.filter(project=internship.project).exists()

    def test_definitive_without_admin_returns_400(self, api_client, t_office_member, t_education, internship):
        """The ``internship.definitive`` code returns 400 when no admin exists."""
        api_client.force_authenticate(user=t_office_member)
        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.definitive"})

        assert response.status_code == status.BAD_REQUEST
        assert response.data["detail"]
        assert not EmailLog.objects.filter(project=internship.project).exists()


@pytest.mark.api
class TestSendEmailWithAdmin:
    """Place-directed emails are scheduled when an admin contact exists."""

    def test_approve_with_admin_schedules_email(
        self, api_client, t_office_member, t_education, internship, approve_template
    ):
        """The ``internship.approve`` code queues an EmailLog tagged ``_type:internship.approve``."""
        api_client.force_authenticate(user=t_office_member)
        ContactFactory.create(place=internship.place, is_admin=True)
        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.approve"})

        assert response.status_code == status.NO_CONTENT
        assert _has_email_log(internship.project, "_type:internship.approve")

    def test_definitive_with_admin_schedules_email(
        self, api_client, t_office_member, t_education, internship, t_project, definitive_template
    ):
        """Under ``automatic_internship_approval`` the ``internship.definitive`` code queues an EmailLog."""
        api_client.force_authenticate(user=t_office_member)
        ContactFactory.create(place=internship.place, is_admin=True)

        education = t_project.education
        education.config = {**education.config, "automatic_internship_approval": True}
        education.save()

        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.definitive"})

        assert response.status_code == status.NO_CONTENT
        assert _has_email_log(internship.project, "_type:internship.definitive")
