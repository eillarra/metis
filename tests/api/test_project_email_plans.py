from datetime import timedelta
from http import HTTPStatus as status

import pytest
from django.urls import reverse
from django.utils import timezone

from metis.models.emails import EmailLog, EmailPlan
from tests._factories import EmailPlanFactory, ProjectFactory, StudentFactory


@pytest.fixture
def email_plan(t_project, t_office_member):  # noqa: D103
    return EmailPlanFactory(project=t_project, created_by=t_office_member)


@pytest.fixture
def valid_email_plan_data():  # noqa: D103
    return {
        "subject": "Test Email Plan",
        "content": "This is a test email content",
        "recipient_filters": {
            "target_type": "students",
            "is_active": True,
        },
        "send_at": (timezone.now() + timedelta(hours=1)).isoformat(),
        "is_draft": True,
        "is_direct": False,
    }


@pytest.fixture
def named_student_plan(t_project, t_office_member):
    """A saved plan that names one student of the project as its only recipient.

    The student is inactive, so a fallback to the default (all active students)
    filters would render another name: the assertions can only hold when the
    plan's own filters are used.
    """
    student = StudentFactory(
        project=t_project,
        is_active=False,
        user__first_name="Stella",
        user__last_name="Student",
    )
    return EmailPlanFactory(
        project=t_project,
        created_by=t_office_member,
        subject="Hi {{ user.first_name }}",
        content="Hello {{ user.first_name }}",
        recipient_filters={"target_type": "students", "custom_recipient_ids": [student.user_id]},
    )


def _plan_url(action: str, plan) -> str:
    """Build the URL of a detail action on a saved email plan.

    :param action: The url path of the action.
    :param plan: The email plan.
    :returns: The reversed URL.
    """
    return reverse(
        f"v1:project-email-plan-{action}",
        args=[plan.project.education_id, plan.project_id, plan.id],
    )


def _test_email_log(plan, rendered_subject: str) -> EmailLog:
    """Return the email log that a test-send of the plan queued.

    :param plan: The email plan that was test-sent.
    :param rendered_subject: The rendered subject of the queued test email.
    :returns: The queued test email log.
    """
    return EmailLog.objects.filter(project=plan.project, subject=f"[TEST] {rendered_subject}").latest("id")


@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "email_plan_list": status.FORBIDDEN,
        "email_plan_detail": status.FORBIDDEN,
        "email_plan_create": status.FORBIDDEN,
        "email_plan_update": status.FORBIDDEN,
        "email_plan_delete": status.FORBIDDEN,
        "preview_recipients": status.FORBIDDEN,
        "preview_filters": status.FORBIDDEN,
    }

    def test_list_email_plans(self, api_client, t_project):  # noqa: D102
        url = reverse("v1:project-email-plan-list", args=[t_project.education_id, t_project.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["email_plan_list"]

    def test_retrieve_email_plan(self, api_client, t_project, email_plan):  # noqa: D102
        url = reverse("v1:project-email-plan-detail", args=[t_project.education_id, t_project.id, email_plan.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["email_plan_detail"]

    def test_create_email_plan(self, api_client, t_project, valid_email_plan_data):  # noqa: D102
        url = reverse("v1:project-email-plan-list", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, data=valid_email_plan_data, format="json")
        assert response.status_code == self.expected_status_codes["email_plan_create"]

    def test_update_email_plan(self, api_client, t_project, email_plan, valid_email_plan_data):  # noqa: D102
        url = reverse("v1:project-email-plan-detail", args=[t_project.education_id, t_project.id, email_plan.id])
        response = api_client.put(url, data=valid_email_plan_data, format="json")
        assert response.status_code == self.expected_status_codes["email_plan_update"]

    def test_delete_email_plan(self, api_client, t_project, email_plan):  # noqa: D102
        url = reverse("v1:project-email-plan-detail", args=[t_project.education_id, t_project.id, email_plan.id])
        response = api_client.delete(url)
        assert response.status_code == self.expected_status_codes["email_plan_delete"]

    def test_preview_recipients(self, api_client, t_project, email_plan):  # noqa: D102
        """Test previewing recipients for an existing email plan."""
        url = reverse(
            "v1:project-email-plan-preview-recipients", args=[t_project.education_id, t_project.id, email_plan.id]
        )
        response = api_client.post(url)
        assert response.status_code == self.expected_status_codes["preview_recipients"]

    def test_preview_filters(self, api_client, t_project):  # noqa: D102
        url = reverse("v1:project-email-plan-preview-filters", args=[t_project.education_id, t_project.id])
        data = {"recipient_filters": {"target_type": "students"}}
        response = api_client.post(url, data=data, format="json")
        assert response.status_code == self.expected_status_codes["preview_filters"]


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
        "email_plan_list": status.OK,
        "email_plan_detail": status.OK,
        "email_plan_create": status.CREATED,
        "email_plan_update": status.OK,
        "email_plan_delete": status.NO_CONTENT,
        "preview_recipients": status.OK,
        "preview_filters": status.OK,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_office_member)

    def test_list_email_plans(self, api_client, t_project, email_plan):  # noqa: D102
        url = reverse("v1:project-email-plan-list", args=[t_project.education_id, t_project.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["email_plan_list"]
        assert len(response.data) == 1
        assert response.data[0]["id"] == email_plan.id
        assert response.data[0]["subject"] == email_plan.subject

    def test_list_email_plans_empty(self, api_client, t_project):  # noqa: D102
        url = reverse("v1:project-email-plan-list", args=[t_project.education_id, t_project.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["email_plan_list"]
        assert len(response.data) == 0

    def test_retrieve_email_plan(self, api_client, t_project, email_plan):  # noqa: D102
        url = reverse("v1:project-email-plan-detail", args=[t_project.education_id, t_project.id, email_plan.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["email_plan_detail"]
        assert response.data["id"] == email_plan.id
        assert response.data["subject"] == email_plan.subject
        assert response.data["content"] == email_plan.content
        assert "recipient_filters" in response.data
        assert "recipient_count" in response.data

    def test_create_email_plan(self, api_client, t_project, t_office_member, valid_email_plan_data):  # noqa: D102
        url = reverse("v1:project-email-plan-list", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, data=valid_email_plan_data, format="json")
        assert response.status_code == self.expected_status_codes["email_plan_create"]

        # Check that the email plan was created correctly
        email_plan = EmailPlan.objects.get(id=response.data["id"])
        assert email_plan.subject == valid_email_plan_data["subject"]
        assert email_plan.content == valid_email_plan_data["content"]
        assert email_plan.project == t_project
        assert email_plan.created_by == t_office_member
        assert email_plan.is_draft == valid_email_plan_data["is_draft"]

    def test_create_email_plan_auto_adjust_send_time(self, api_client, t_project, valid_email_plan_data):  # noqa: D102
        """Test that creating an email plan with send_at too soon auto-adjusts the time."""
        past_time = timezone.now() - timedelta(hours=1)
        valid_email_plan_data["send_at"] = past_time.isoformat()
        url = reverse("v1:project-email-plan-list", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, data=valid_email_plan_data, format="json")
        assert response.status_code == status.CREATED

        # Check that the send_at was auto-adjusted to at least 5 minutes from now
        email_plan = EmailPlan.objects.get(id=response.data["id"])
        min_expected_time = timezone.now() + timedelta(minutes=4, seconds=30)  # Some buffer for test execution time
        assert email_plan.send_at >= min_expected_time

    def test_create_email_plan_valid_send_time(self, api_client, t_project, valid_email_plan_data):  # noqa: D102
        """Test that creating an email plan with valid send_at preserves the time."""
        future_time = timezone.now() + timedelta(hours=2)
        valid_email_plan_data["send_at"] = future_time.isoformat()
        url = reverse("v1:project-email-plan-list", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, data=valid_email_plan_data, format="json")
        assert response.status_code == status.CREATED

        # Check that the send_at was preserved (within a small margin for processing time)
        email_plan = EmailPlan.objects.get(id=response.data["id"])
        time_diff = abs((email_plan.send_at - future_time).total_seconds())
        assert time_diff < 5  # Should be very close to the original time

    def test_create_email_plan_invalid_filters(self, api_client, t_project, valid_email_plan_data):  # noqa: D102
        """Test that creating an email plan with invalid recipient filters fails."""
        valid_email_plan_data["recipient_filters"] = {"target_type": "invalid_type"}
        url = reverse("v1:project-email-plan-list", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, data=valid_email_plan_data, format="json")
        assert response.status_code == status.BAD_REQUEST

    def test_update_email_plan(self, api_client, t_project, email_plan, valid_email_plan_data):  # noqa: D102
        url = reverse("v1:project-email-plan-detail", args=[t_project.education_id, t_project.id, email_plan.id])
        valid_email_plan_data["subject"] = "Updated Subject"
        response = api_client.put(url, data=valid_email_plan_data, format="json")
        assert response.status_code == self.expected_status_codes["email_plan_update"]

        email_plan.refresh_from_db()
        assert email_plan.subject == "Updated Subject"

    def test_partial_update_email_plan(self, api_client, t_project, email_plan):  # noqa: D102
        url = reverse("v1:project-email-plan-detail", args=[t_project.education_id, t_project.id, email_plan.id])
        data = {"subject": "Partially Updated Subject"}
        response = api_client.patch(url, data=data, format="json")
        assert response.status_code == self.expected_status_codes["email_plan_update"]

        email_plan.refresh_from_db()
        assert email_plan.subject == "Partially Updated Subject"

    def test_delete_email_plan(self, api_client, t_project, email_plan):  # noqa: D102
        email_plan_id = email_plan.id
        url = reverse("v1:project-email-plan-detail", args=[t_project.education_id, t_project.id, email_plan.id])
        response = api_client.delete(url)
        assert response.status_code == self.expected_status_codes["email_plan_delete"]

        # Check that the email plan was actually deleted
        assert not EmailPlan.objects.filter(id=email_plan_id).exists()

    def test_preview_recipients(self, api_client, t_project, email_plan):  # noqa: D102
        """Test previewing recipients for an existing email plan."""
        url = reverse(
            "v1:project-email-plan-preview-recipients", args=[t_project.education_id, t_project.id, email_plan.id]
        )
        response = api_client.post(url)
        assert response.status_code == self.expected_status_codes["preview_recipients"]
        assert "recipient_count" in response.data
        assert "recipients" in response.data
        assert isinstance(response.data["recipient_count"], int)
        assert isinstance(response.data["recipients"], list)

    def test_preview_filters(self, api_client, t_project):  # noqa: D102
        """Test previewing recipients based on filters without creating an email plan."""
        url = reverse("v1:project-email-plan-preview-filters", args=[t_project.education_id, t_project.id])
        data = {
            "recipient_filters": {
                "target_type": "students",
                "is_active": True,
            }
        }
        response = api_client.post(url, data=data, format="json")
        assert response.status_code == self.expected_status_codes["preview_filters"]
        assert "recipient_count" in response.data
        assert "recipients" in response.data
        assert isinstance(response.data["recipient_count"], int)
        assert isinstance(response.data["recipients"], list)

    def test_preview_filters_invalid(self, api_client, t_project):  # noqa: D102
        """Test that preview with invalid filters returns an error."""
        url = reverse("v1:project-email-plan-preview-filters", args=[t_project.education_id, t_project.id])
        data = {"recipient_filters": {"target_type": "invalid_type"}}
        response = api_client.post(url, data=data, format="json")
        assert response.status_code == status.BAD_REQUEST
        assert "error" in response.data

    def test_preview_recipients_out_of_scope_id_does_not_count(self, api_client, t_project, t_office_member):
        """An out-of-project named recipient is dropped, not sent to."""
        other_project = ProjectFactory(education=t_project.education)
        other_student = StudentFactory(project=other_project)
        plan = EmailPlanFactory(
            project=t_project,
            created_by=t_office_member,
            recipient_filters={
                "target_type": "students",
                "custom_recipient_ids": [other_student.user.id],
            },
        )
        url = reverse("v1:project-email-plan-preview-recipients", args=[t_project.education_id, t_project.id, plan.id])
        response = api_client.post(url)

        assert response.status_code == status.OK
        assert response.data["recipient_count"] == 0
        assert response.data["recipients"] == []

    def test_preview_filters_out_of_scope_id_does_not_count(self, api_client, t_project):
        """An out-of-project named recipient is dropped at filter preview too."""
        other_project = ProjectFactory(education=t_project.education)
        other_student = StudentFactory(project=other_project)
        url = reverse("v1:project-email-plan-preview-filters", args=[t_project.education_id, t_project.id])
        response = api_client.post(
            url,
            data={
                "recipient_filters": {
                    "target_type": "students",
                    "custom_recipient_ids": [other_student.user.id],
                }
            },
            format="json",
        )

        assert response.status_code == status.OK
        assert response.data["recipient_count"] == 0
        assert response.data["recipients"] == []

    @pytest.mark.parametrize(
        "body",
        [{}, {"recipient_filters": {}}],
        ids=["no-filters-in-body", "empty-recipient-filters"],
    )
    def test_render_preview_without_filters_uses_plan_recipients(self, api_client, named_student_plan, body):
        """Previewing a saved plan without filters uses the plan's own recipients."""
        response = api_client.post(_plan_url("render-preview", named_student_plan), data=body, format="json")

        assert response.status_code == status.OK
        assert "Hello Stella" in response.data["rendered_body"]

    def test_render_preview_with_invalid_filters_falls_back_to_plan_recipients(self, api_client, named_student_plan):
        """Invalid filters in the body fall back to the plan's own recipients."""
        response = api_client.post(
            _plan_url("render-preview", named_student_plan),
            data={"recipient_filters": {"target_type": "invalid_type"}},
            format="json",
        )

        assert response.status_code == status.OK
        assert "Hello Stella" in response.data["rendered_body"]

    def test_render_preview_with_valid_filters_uses_body_recipients(self, api_client, t_project, named_student_plan):
        """Valid filters in the body win over the filters stored on the plan."""
        other_student = StudentFactory(
            project=t_project,
            is_active=False,
            user__first_name="Ford",
            user__last_name="Prefect",
        )

        response = api_client.post(
            _plan_url("render-preview", named_student_plan),
            data={
                "recipient_filters": {
                    "target_type": "students",
                    "custom_recipient_ids": [other_student.user_id],
                }
            },
            format="json",
        )

        assert response.status_code == status.OK
        assert "Hello Ford" in response.data["rendered_body"]

    def test_render_preview_of_a_broken_template_returns_the_error_text(self, api_client, named_student_plan):
        """A template that cannot be parsed renders readable error text instead of a 500."""
        response = api_client.post(
            _plan_url("render-preview", named_student_plan),
            data={"subject": "{{", "content": "{% if %}"},
            format="json",
        )

        assert response.status_code == status.OK
        assert response.data["rendered_subject"].startswith("Error rendering subject:")
        assert response.data["rendered_body"].startswith("Error rendering body:")

    @pytest.mark.parametrize(
        "body",
        [{}, {"recipient_filters": {}}],
        ids=["no-filters-in-body", "empty-recipient-filters"],
    )
    def test_send_test_without_filters_uses_plan_recipients(self, api_client, named_student_plan, body):
        """Test-sending a saved plan without filters uses the plan's own recipients."""
        response = api_client.post(_plan_url("send-test", named_student_plan), data=body, format="json")

        assert response.status_code == status.OK
        assert response.data["status"] == "sent"
        log = _test_email_log(named_student_plan, "Hi Stella")
        assert "Hello Stella" in log.body

    def test_send_test_with_invalid_filters_falls_back_to_plan_recipients(self, api_client, named_student_plan):
        """Invalid filters in the body fall back to the plan's own recipients."""
        response = api_client.post(
            _plan_url("send-test", named_student_plan),
            data={"recipient_filters": {"target_type": "invalid_type"}},
            format="json",
        )

        assert response.status_code == status.OK
        assert response.data["status"] == "sent"
        log = _test_email_log(named_student_plan, "Hi Stella")
        assert "Hello Stella" in log.body

    def test_search_email_plans(self, api_client, t_project, t_office_member):  # noqa: D102
        """Test searching email plans by subject and content."""
        # Create email plans with different subjects
        EmailPlanFactory(
            project=t_project,
            created_by=t_office_member,
            subject="Important Student Update",
            content="Details about internships",
        )
        EmailPlanFactory(
            project=t_project,
            created_by=t_office_member,
            subject="Mentor Meeting",
            content="Meeting with mentors next week",
        )

        url = reverse("v1:project-email-plan-list", args=[t_project.education_id, t_project.id])

        # Search by subject
        response = api_client.get(url, {"search": "Student"})
        assert response.status_code == status.OK
        assert len(response.data) == 1
        assert "Student" in response.data[0]["subject"]

        # Search by content
        response = api_client.get(url, {"search": "mentors"})
        assert response.status_code == status.OK
        assert len(response.data) == 1
        assert "Mentor" in response.data[0]["subject"]

    def test_filter_by_draft_status(self, api_client, t_project, t_office_member):  # noqa: D102
        """Test filtering email plans by draft status."""
        EmailPlanFactory(project=t_project, created_by=t_office_member, is_draft=True)
        EmailPlanFactory(project=t_project, created_by=t_office_member, is_draft=False)

        url = reverse("v1:project-email-plan-list", args=[t_project.education_id, t_project.id])
        response = api_client.get(url)
        assert response.status_code == status.OK
        assert len(response.data) == 2

    def test_list_email_plans_recipient_counts_batched(self, api_client, t_project, t_office_member, monkeypatch):
        """Regression METIS-BACKEND-8P: plans with identical filters compute the count once."""
        from metis.services.email_recipients import EmailRecipientService
        from tests._factories import UserFactory

        EmailPlanFactory(project=t_project, created_by=t_office_member)
        EmailPlanFactory(project=t_project, created_by=t_office_member)
        EmailPlanFactory(project=t_project, created_by=t_office_member, recipient_filters={"target_type": "contacts"})

        calls = []

        def fake_get_recipients(project, filters):
            calls.append(filters)
            return [UserFactory(), UserFactory()]

        monkeypatch.setattr(EmailRecipientService, "get_recipients", staticmethod(fake_get_recipients))

        url = reverse("v1:project-email-plan-list", args=[t_project.education_id, t_project.id])
        response = api_client.get(url)

        assert response.status_code == status.OK
        assert len(response.data) == 3
        assert len(calls) == 2
        assert all(plan["recipient_count"] == 2 for plan in response.data)

    def test_cross_project_access_denied(self, api_client, t_education, t_project, t_office_member):  # noqa: D102
        """Test that office members cannot access email plans from other projects."""
        other_project = ProjectFactory(education=t_education)
        other_email_plan = EmailPlanFactory(project=other_project, created_by=t_office_member)

        # Try to access the other project's email plan via current project URL
        url = reverse("v1:project-email-plan-detail", args=[t_education.id, t_project.id, other_email_plan.id])
        response = api_client.get(url)
        assert response.status_code == status.NOT_FOUND
