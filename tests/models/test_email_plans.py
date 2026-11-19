"""Tests for EmailPlan model."""

from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from metis.models.emails import EmailPlan, EmailPlanFilters
from tests._factories import EmailPlanFactory, ProjectFactory, StudentFactory


@pytest.fixture
def email_plan(t_project, t_office_member):
    """Return a sample EmailPlan instance."""
    return EmailPlanFactory(
        project=t_project, created_by=t_office_member, recipient_filters={"target_type": "students"}
    )


@pytest.mark.django_db
class TestEmailPlanFilters:
    """Tests for EmailPlanFilters Pydantic model."""

    def test_valid_filters(self):
        """Test creating valid EmailPlanFilters."""
        filters = EmailPlanFilters(target_type="students", period_ids=[1, 2])
        assert filters.target_type == "students"
        assert filters.period_ids == [1, 2]

    def test_custom_recipients(self):
        """Test EmailPlanFilters with custom recipients."""
        filters = EmailPlanFilters(target_type="students", custom_recipient_ids=[1, 2, 3])
        assert filters.custom_recipient_ids == [1, 2, 3]

    def test_invalid_target_type(self):
        """Test EmailPlanFilters with invalid target type."""
        with pytest.raises(ValueError):
            # Use invalid dict to bypass type checking
            EmailPlanFilters.model_validate({"target_type": "invalid"})

    def test_minimal_filters(self):
        """Test EmailPlanFilters with minimal required fields."""
        filters = EmailPlanFilters(target_type="contacts", contact_types=["mentor"])
        assert filters.target_type == "contacts"
        assert filters.contact_types == ["mentor"]

    @pytest.mark.parametrize(
        ("target_type", "empty_filter"),
        [
            ("students", {"block_ids": []}),
            ("students_with_internship", {"period_ids": []}),
            ("contacts_with_availability", {"period_ids": []}),
            ("contacts_with_internship", {"period_ids": []}),
        ],
    )
    def test_has_valid_filters_rejects_an_explicitly_empty_selection(self, target_type, empty_filter):
        """An explicitly empty block or period selection is rejected."""
        filters = EmailPlanFilters(target_type=target_type, **empty_filter)

        with pytest.raises(ValueError, match="At least one"):
            _ = filters.has_valid_filters

    @pytest.mark.parametrize(
        "target_type",
        [
            "students",
            "students_with_internship",
            "contacts",
            "contacts_with_availability",
            "contacts_with_internship",
            "supervisors",
        ],
    )
    def test_has_valid_filters_accepts_a_missing_selection(self, target_type):
        """A missing selection (None) is not an empty selection."""
        assert EmailPlanFilters(target_type=target_type).has_valid_filters is True


@pytest.mark.django_db
class TestEmailPlanModel:
    """Tests for EmailPlan model functionality."""

    def test_string_representation(self, email_plan):
        """Test EmailPlan string representation."""
        expected = f"{email_plan.subject} (draft) - {email_plan.send_at}"
        assert str(email_plan) == expected

    def test_string_representation_ready_plan(self, email_plan):
        """Test EmailPlan string representation when not draft."""
        email_plan.is_draft = False
        email_plan.save()
        expected = f"{email_plan.subject} - {email_plan.send_at}"
        assert str(email_plan) == expected

    def test_string_representation_direct_plan(self, email_plan):
        """Test EmailPlan string representation for direct messages."""
        email_plan.is_direct = True
        email_plan.save()
        expected = f"{email_plan.subject} (draft) (direct) - {email_plan.send_at}"
        assert str(email_plan) == expected

    def test_get_recipient_filters(self, email_plan):
        """Test getting validated recipient filters."""
        filters = email_plan.get_recipient_filters()
        assert isinstance(filters, EmailPlanFilters)
        assert filters.target_type == "students"

    def test_clean_validation_send_time_auto_adjust(self, email_plan):
        """Test send_at is automatically adjusted when too soon."""
        now = timezone.now()
        original_time = now + timedelta(minutes=2)
        email_plan.send_at = original_time
        email_plan.clean()

        # Should be automatically adjusted to at least 5 minutes from the original 'now'
        expected_min_time = now + timedelta(minutes=5)
        assert email_plan.send_at >= expected_min_time
        # Should also be different from the original time
        assert email_plan.send_at != original_time

    def test_clean_validation_send_time_valid(self, email_plan):
        """Test validation passes when send_at is far enough in the future."""
        email_plan.send_at = timezone.now() + timedelta(minutes=10)
        email_plan.clean()  # Should not raise

    def test_save_auto_adjusts_send_time(self, email_plan):
        """Test save method automatically adjusts send_at when too soon."""
        now = timezone.now()
        original_time = now + timedelta(minutes=1)
        email_plan.send_at = original_time
        email_plan.save()

        # Should be automatically adjusted to at least 5 minutes from the original 'now'
        expected_min_time = now + timedelta(minutes=5)
        assert email_plan.send_at >= expected_min_time
        # Should also be different from the original time
        assert email_plan.send_at != original_time

    def test_clean_validation_invalid_filters(self, email_plan):
        """Test validation fails with invalid recipient filters."""
        email_plan.recipient_filters = {"target_type": "invalid"}
        with pytest.raises(ValidationError, match="Invalid recipient filters"):
            email_plan.clean()

    def test_clean_validation_valid_filters(self, email_plan):
        """Test validation passes with valid recipient filters."""
        email_plan.recipient_filters = {"target_type": "contacts", "period_ids": [1, 2], "contact_types": ["mentor"]}
        email_plan.clean()  # Should not raise


@pytest.mark.django_db
class TestEmailPlanPermissions:
    """Tests for EmailPlan permission methods."""

    def test_can_be_managed_by_office_member(self, email_plan, t_office_member):
        """Test office member can manage email plan."""
        assert email_plan.can_be_managed_by(t_office_member) is True

    def test_can_be_managed_by_random_user(self, email_plan, t_random_user):
        """Test random user cannot manage email plan."""
        assert email_plan.can_be_managed_by(t_random_user) is False

    def test_can_be_managed_by_creator(self, t_project, t_random_user):
        """Test creator can manage their own email plan if they have permissions."""
        # Even if user created the plan, they need education permissions
        email_plan = EmailPlanFactory(project=t_project, created_by=t_random_user)
        assert email_plan.can_be_managed_by(t_random_user) is False


@pytest.mark.django_db
class TestEmailPlanQueryMethods:
    """Tests for EmailPlan query and utility methods."""

    def test_get_recipients_students(self, email_plan):
        """Test getting student recipients."""
        # This will test the integration with EmailRecipientService
        recipients = email_plan.get_recipients()
        assert isinstance(recipients, list)
        # Detailed recipient testing should be in service tests

    def test_get_recipients_custom(self, email_plan, t_project, t_office_member):
        """Custom recipients are restricted to the project's audience.

        A plan may only reach the people of its own project, so an education office
        member is no recipient, not even in the same education.
        """
        email_plan.recipient_filters = {"target_type": "students", "custom_recipient_ids": [t_office_member.id]}
        email_plan.save()

        recipients = email_plan.get_recipients()
        assert t_office_member not in recipients

    def test_get_recipients_custom_project_student(self, email_plan, t_project):
        """A student of the project is a recipient when named explicitly."""
        student = StudentFactory(project=t_project)
        email_plan.recipient_filters = {"target_type": "students", "custom_recipient_ids": [student.user.id]}
        email_plan.save()

        recipients = email_plan.get_recipients()
        assert student.user in recipients


@pytest.mark.django_db
class TestEmailPlanFiltering:
    """Tests for EmailPlan filtering and querying."""

    def test_filter_non_direct_plans(self, t_project, t_office_member):
        """Test filtering out direct messages from planned emails."""
        # Create regular plan
        regular_plan = EmailPlanFactory(project=t_project, created_by=t_office_member, is_direct=False)

        # Create direct message
        EmailPlanFactory(project=t_project, created_by=t_office_member, is_direct=True)

        planned_emails = EmailPlan.objects.filter(is_direct=False)
        assert regular_plan in planned_emails
        assert planned_emails.count() == 1

    def test_filter_drafts(self, t_project, t_office_member):
        """Test filtering draft vs ready plans."""
        draft_plan = EmailPlanFactory(project=t_project, created_by=t_office_member, is_draft=True)

        ready_plan = EmailPlanFactory(project=t_project, created_by=t_office_member, is_draft=False)

        drafts = EmailPlan.objects.filter(is_draft=True)
        ready = EmailPlan.objects.filter(is_draft=False)

        assert draft_plan in drafts
        assert ready_plan in ready
        assert drafts.count() == 1
        assert ready.count() == 1

    def test_filter_by_project(self, t_office_member, t_education):
        """Test filtering plans by project."""
        project1 = ProjectFactory(education=t_education)
        project2 = ProjectFactory(education=t_education)

        plan1 = EmailPlanFactory(project=project1, created_by=t_office_member)
        EmailPlanFactory(project=project2, created_by=t_office_member)

        project1_plans = EmailPlan.objects.filter(project=project1)
        assert plan1 in project1_plans
        assert project1_plans.count() == 1


@pytest.mark.django_db
class TestEmailPlanOrdering:
    """Tests for EmailPlan default ordering."""

    def test_default_ordering(self, t_project, t_office_member):
        """Test default ordering by send_at descending."""
        now = timezone.now()

        plan1 = EmailPlanFactory(project=t_project, created_by=t_office_member, send_at=now + timedelta(hours=1))
        plan2 = EmailPlanFactory(project=t_project, created_by=t_office_member, send_at=now + timedelta(hours=2))
        plan3 = EmailPlanFactory(project=t_project, created_by=t_office_member, send_at=now + timedelta(hours=3))

        plans = list(EmailPlan.objects.all())
        assert plans[0] == plan3  # Latest send_at first
        assert plans[1] == plan2
        assert plans[2] == plan1
