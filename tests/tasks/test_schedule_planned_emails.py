from unittest.mock import patch

import pytest
from django.utils import timezone

from metis.models.emails import EmailPlan
from metis.tasks.emails import schedule_planned_emails
from tests._factories import EmailPlanFactory, ProjectFactory, StudentFactory, UserFactory


@pytest.mark.django_db
def test_schedule_planned_emails_processes_due_plans():
    """Test that due email plans are processed."""
    # Setup
    user = UserFactory()
    project = ProjectFactory()

    # Create a student in the project to be a recipient
    student = StudentFactory(project=project)

    # Create a plan due in the past
    # Note: We must use .update() to bypass the clean() method which prevents
    # scheduling in the past during creation.
    plan = EmailPlanFactory(
        project=project,
        is_draft=False,
        processed_at=None,
        subject="Test Subject",
        content="Hello {{ user.first_name }}",
        recipient_filters={"target_type": "students"},  # Assuming basic filter works
    )
    EmailPlan.objects.filter(id=plan.id).update(send_at=timezone.now() - timezone.timedelta(minutes=10))
    plan.refresh_from_db()

    with patch("metis.tasks.emails.schedule_email") as mock_schedule_email:
        schedule_planned_emails()

        # Verify
        assert mock_schedule_email.call_count == 1

        # Check call args
        call_args = mock_schedule_email.call_args[1]
        assert call_args["subject"] == "Test Subject"
        assert f"Hello {student.user.first_name}" in call_args["text_content"]
        assert call_args["to"] == [student.user.email]

        # Verify plan is marked as processed
        plan.refresh_from_db()
        assert plan.processed_at is not None


@pytest.mark.django_db
def test_schedule_planned_emails_ignores_drafts():
    """Test that draft email plans are ignored."""
    project = ProjectFactory()
    StudentFactory(project=project)

    plan = EmailPlanFactory(
        project=project,
        is_draft=True,
        processed_at=None,
        send_at=timezone.now() - timezone.timedelta(minutes=10),
    )

    with patch("metis.tasks.emails.schedule_email") as mock_schedule_email:
        schedule_planned_emails()

        assert mock_schedule_email.call_count == 0

        plan.refresh_from_db()
        assert plan.processed_at is None


@pytest.mark.django_db
def test_schedule_planned_emails_ignores_future_plans():
    """Test that future email plans are ignored."""
    project = ProjectFactory()
    StudentFactory(project=project)

    plan = EmailPlanFactory(
        project=project,
        is_draft=False,
        processed_at=None,
        send_at=timezone.now() + timezone.timedelta(minutes=10),
    )

    with patch("metis.tasks.emails.schedule_email") as mock_schedule_email:
        schedule_planned_emails()

        assert mock_schedule_email.call_count == 0

        plan.refresh_from_db()
        assert plan.processed_at is None


@pytest.mark.django_db
def test_schedule_planned_emails_ignores_processed_plans():
    """Test that already processed email plans are ignored."""
    project = ProjectFactory()
    StudentFactory(project=project)

    plan = EmailPlanFactory(
        project=project,
        is_draft=False,
        processed_at=timezone.now(),
        send_at=timezone.now() - timezone.timedelta(minutes=10),
        recipient_filters={"target_type": "students"},
    )

    with patch("metis.tasks.emails.schedule_email") as mock_schedule_email:
        schedule_planned_emails()

        assert mock_schedule_email.call_count == 0
