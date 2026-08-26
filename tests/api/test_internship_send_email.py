from http import HTTPStatus as status

import pytest
from django.urls import reverse

from metis.models import EmailLog
from tests._factories import (
    ContactFactory,
    EmailTemplateFactory,
    InternshipFactory,
    MentorFactory,
    StudentFactory,
)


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
    """Return True if an EmailLog for ``project`` carries the ``type_tag``.

    SQLite does not support JSON ``contains`` lookups, so iterate over the
    tags manually.

    :param project: project the email log belongs to.
    :param type_tag: ``_type:`` tag to look for.
    :returns: True if a matching EmailLog exists.
    """
    return any(type_tag in (log.tags or []) for log in EmailLog.objects.filter(project=project).only("tags"))


def _get_email_log(project, type_tag: str) -> EmailLog | None:
    """Return the EmailLog for ``project`` carrying ``type_tag``, or None.

    Mirrors ``_has_email_log`` to stay compatible with SQLite (no JSON ``contains``).

    :param project: project the email log belongs to.
    :param type_tag: ``_type:`` tag to look for.
    :returns: the matching EmailLog, or None when no match is found.
    """
    for log in EmailLog.objects.filter(project=project).only("to", "cc", "tags"):
        if type_tag in (log.tags or []):
            return log
    return None


def _has_recipient(addresses, email: str) -> bool:
    """Return True if ``email`` appears in any address (bare or ``Name <email>``).

    :param addresses: list of stored email addresses.
    :param email: bare email address to look for.
    :returns: True if the email is present in any address.
    """
    return any(email in addr for addr in (addresses or []))


@pytest.mark.api
class TestSendEmailNoAdmin:
    """Place-directed emails return 400 when no admin contact exists."""

    def test_approve_without_admin_returns_bad_request(self, api_client, t_office_member, t_education, internship):
        """The ``internship.approve`` code returns 400 (no EmailLog queued)."""
        api_client.force_authenticate(user=t_office_member)
        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.approve"})

        assert response.status_code == status.BAD_REQUEST
        assert response.data["detail"]
        assert not EmailLog.objects.filter(project=internship.project).exists()

    def test_definitive_without_admin_returns_bad_request(self, api_client, t_office_member, t_education, internship):
        """The ``internship.definitive`` code returns 400 (no EmailLog queued)."""
        api_client.force_authenticate(user=t_office_member)
        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.definitive"})

        assert response.status_code == status.BAD_REQUEST
        assert response.data["detail"]
        assert not EmailLog.objects.filter(project=internship.project).exists()


@pytest.mark.api
class TestSendEmailWithAdmin:
    """Place-directed emails scheduled when an admin contact exists."""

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

    def test_approve_with_multiple_admins_emails_all_recipients(
        self, api_client, t_office_member, t_education, internship, approve_template
    ):
        """The ``internship.approve`` email is queued with all admin emails in ``to`` (display-name format)."""
        api_client.force_authenticate(user=t_office_member)
        ContactFactory.create(place=internship.place, is_admin=True, user__email="admin1@example.com")
        ContactFactory.create(place=internship.place, is_admin=True, user__email="admin2@example.com")
        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.approve"})

        assert response.status_code == status.NO_CONTENT
        log = _get_email_log(internship.project, "_type:internship.approve")
        assert log is not None
        assert len(log.to) == 2
        assert _has_recipient(log.to, "admin1@example.com")
        assert _has_recipient(log.to, "admin2@example.com")
        # Display-name format: every "to" entry wraps the address in angle brackets.
        assert all("<admin1@example.com>" in addr or "<admin2@example.com>" in addr for addr in log.to)
        # No mentors on this internship, so cc stays empty.
        assert log.cc == []

    def test_definitive_with_multiple_admins_emails_all_recipients(
        self, api_client, t_office_member, t_education, internship, t_project, definitive_template
    ):
        """The ``internship.definitive`` email is queued with all admin emails in ``to`` (display-name format)."""
        api_client.force_authenticate(user=t_office_member)
        ContactFactory.create(place=internship.place, is_admin=True, user__email="admin1@example.com")
        ContactFactory.create(place=internship.place, is_admin=True, user__email="admin2@example.com")

        education = t_project.education
        education.config = {**education.config, "automatic_internship_approval": True}
        education.save()

        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.definitive"})

        assert response.status_code == status.NO_CONTENT
        log = _get_email_log(internship.project, "_type:internship.definitive")
        assert log is not None
        assert len(log.to) == 2
        assert _has_recipient(log.to, "admin1@example.com")
        assert _has_recipient(log.to, "admin2@example.com")
        assert all("<admin1@example.com>" in addr or "<admin2@example.com>" in addr for addr in log.to)
        assert log.cc == []

    def test_approve_with_mentor_ccs_mentor(
        self, api_client, t_office_member, t_education, internship, approve_template
    ):
        """The ``internship.approve`` email CCs the internship's mentors."""
        api_client.force_authenticate(user=t_office_member)
        ContactFactory.create(place=internship.place, is_admin=True, user__email="admin@example.com")
        MentorFactory.create(internship=internship, user__email="mentor@example.com")
        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.approve"})

        assert response.status_code == status.NO_CONTENT
        log = _get_email_log(internship.project, "_type:internship.approve")
        assert log is not None
        assert _has_recipient(log.to, "admin@example.com")
        assert not _has_recipient(log.to, "mentor@example.com")
        assert _has_recipient(log.cc, "mentor@example.com")

    def test_definitive_with_mentor_ccs_mentor(
        self, api_client, t_office_member, t_education, internship, t_project, definitive_template
    ):
        """The ``internship.definitive`` email CCs the internship's mentors."""
        api_client.force_authenticate(user=t_office_member)
        ContactFactory.create(place=internship.place, is_admin=True, user__email="admin@example.com")
        MentorFactory.create(internship=internship, user__email="mentor@example.com")

        education = t_project.education
        education.config = {**education.config, "automatic_internship_approval": True}
        education.save()

        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.definitive"})

        assert response.status_code == status.NO_CONTENT
        log = _get_email_log(internship.project, "_type:internship.definitive")
        assert log is not None
        assert _has_recipient(log.to, "admin@example.com")
        assert not _has_recipient(log.to, "mentor@example.com")
        assert _has_recipient(log.cc, "mentor@example.com")

    def test_approve_excludes_mentor_already_admin_from_cc(
        self, api_client, t_office_member, t_education, internship, approve_template
    ):
        """A mentor who is also a place admin is only in ``to``, never duplicated in ``cc``."""
        api_client.force_authenticate(user=t_office_member)
        admin_contact = ContactFactory.create(place=internship.place, is_admin=True, user__email="shared@example.com")
        MentorFactory.create(internship=internship, user=admin_contact.user)
        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.approve"})

        assert response.status_code == status.NO_CONTENT
        log = _get_email_log(internship.project, "_type:internship.approve")
        assert log is not None
        assert _has_recipient(log.to, "shared@example.com")
        assert not _has_recipient(log.cc, "shared@example.com")

    def test_definitive_excludes_mentor_already_admin_from_cc(
        self, api_client, t_office_member, t_education, internship, t_project, definitive_template
    ):
        """A mentor who is also a place admin is only in ``to``, never duplicated in ``cc``."""
        api_client.force_authenticate(user=t_office_member)
        admin_contact = ContactFactory.create(place=internship.place, is_admin=True, user__email="shared@example.com")
        MentorFactory.create(internship=internship, user=admin_contact.user)

        education = t_project.education
        education.config = {**education.config, "automatic_internship_approval": True}
        education.save()

        url = _send_email_url(t_education.id, internship.project_id, internship.id)

        response = api_client.post(url, {"code": "internship.definitive"})

        assert response.status_code == status.NO_CONTENT
        log = _get_email_log(internship.project, "_type:internship.definitive")
        assert log is not None
        assert _has_recipient(log.to, "shared@example.com")
        assert not _has_recipient(log.cc, "shared@example.com")
