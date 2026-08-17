from http import HTTPStatus as status

import pytest
from django.urls import reverse
from django.utils import timezone

from metis.models import EmailLog
from tests._factories import EmailLogFactory


@pytest.fixture
def email(t_project):  # noqa: D103
    return EmailLogFactory(project=t_project)


@pytest.fixture
def sent_email(t_project):  # noqa: D103
    """Return an EmailLog that has been sent (sent_at is set)."""
    return EmailLogFactory(project=t_project, sent_at=timezone.now())


@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "email_list": status.FORBIDDEN,
        "email_detail": status.FORBIDDEN,
        "email_resend": status.FORBIDDEN,
    }

    def _get_text_create_data(self):
        return {}

    def _get_text_update_data(self):
        return {}

    def test_list_emails(self, api_client, t_project):  # noqa: D102
        url = reverse("v1:project-email-list", args=[t_project.education_id, t_project.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["email_list"]

    def test_retrieve_email(self, api_client, t_project, email):  # noqa: D102
        url = reverse("v1:project-email-detail", args=[t_project.education_id, t_project.id, email.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["email_detail"]

    def test_resend_email(self, api_client, t_project, sent_email):  # noqa: D102
        url = reverse("v1:project-email-resend", args=[t_project.education_id, t_project.id, sent_email.id])
        response = api_client.post(url)
        assert response.status_code == self.expected_status_codes["email_resend"]


class TestForAuthenticated(TestForAnonymous):
    """Tests for authenticated users."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_random_user):  # noqa: D102
        api_client.force_authenticate(user=t_random_user)


class TestForOtherEducationOfficeMember(TestForAuthenticated):
    """Tests for an office member in another education."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_random_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_random_office_member)


class TestForOfficeMember(TestForAuthenticated):
    """Tests for an office member in t_education."""

    expected_status_codes = {
        "email_list": status.OK,
        "email_detail": status.OK,
        "email_resend": status.CREATED,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_office_member)


@pytest.mark.api
class TestResendEmail:
    """Behaviour tests for the project-email resend action."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_office_member)

    def test_resend_creates_duplicate(self, api_client, t_project, sent_email):  # noqa: D102
        url = reverse("v1:project-email-resend", args=[t_project.education_id, t_project.id, sent_email.id])
        response = api_client.post(url)

        assert response.status_code == status.CREATED
        new_email = EmailLog.objects.get(id=response.data["id"])
        assert new_email.sent_at is None
        assert new_email.subject == sent_email.subject
        assert new_email.to == sent_email.to
        assert new_email.from_email == sent_email.from_email
        assert new_email.bcc == sent_email.bcc
        assert new_email.reply_to == sent_email.reply_to
        assert new_email.body == sent_email.body

    def test_resend_adds_resend_tag_and_preserves_type(self, api_client, t_project):  # noqa: D102
        original = EmailLogFactory(
            project=t_project,
            sent_at=timezone.now(),
            tags=["_type:certificate", "user.id:42"],
        )
        url = reverse("v1:project-email-resend", args=[t_project.education_id, t_project.id, original.id])
        response = api_client.post(url)

        assert response.status_code == status.CREATED
        new_email = EmailLog.objects.get(id=response.data["id"])
        assert f"_resend.id:{original.id}" in new_email.tags
        # Original type tag preserved
        assert "_type:certificate" in new_email.tags
        assert "user.id:42" in new_email.tags

    def test_resend_unsent_email_returns_bad_request(self, api_client, t_project, email):  # noqa: D102
        # `email` fixture has sent_at=None
        url = reverse("v1:project-email-resend", args=[t_project.education_id, t_project.id, email.id])
        response = api_client.post(url)

        assert response.status_code == status.BAD_REQUEST
        assert "not been sent" in response.data["detail"]

    def test_resend_queued_duplicate_returns_conflict(self, api_client, t_project, sent_email):  # noqa: D102
        # Create a queued resend manually
        EmailLog.objects.create(
            project=t_project,
            from_email=sent_email.from_email,
            to=list(sent_email.to),
            bcc=list(sent_email.bcc),
            reply_to=list(sent_email.reply_to),
            subject=sent_email.subject,
            body=sent_email.body,
            sent_at=None,
            tags=list(sent_email.tags) + [f"_resend.id:{sent_email.id}"],
        )

        url = reverse("v1:project-email-resend", args=[t_project.education_id, t_project.id, sent_email.id])
        response = api_client.post(url)

        assert response.status_code == status.CONFLICT
        assert "already exists" in response.data["detail"]
