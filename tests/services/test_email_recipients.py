"""Tests for EmailRecipientService."""

import pytest

from metis.models.emails import EmailPlanFilters
from metis.models.stages.internships import Internship
from metis.services.email_recipients import EmailRecipientService
from tests._factories import (
    ContactFactory,
    InternshipFactory,
    MentorFactory,
    PlaceFactory,
    ProgramBlockFactory,
    ProgramInternshipFactory,
    ProjectFactory,
    ProjectPlaceAvailabilityFactory,
    ProjectPlaceFactory,
    StudentFactory,
)


@pytest.fixture
def project():
    """Return a sample Project instance."""
    return ProjectFactory()


@pytest.fixture
def block(project):
    """Return a block linked to project's program."""
    return ProgramBlockFactory(program=project.program)


@pytest.fixture
def student_in_block(project, block):
    """Return a student linked to the project and block."""
    student = StudentFactory(project=project, block=block)
    return student


@pytest.fixture
def internship_period(project, block):
    """Return a period linked to the block."""
    # Create ProgramInternship in the block
    pi = ProgramInternshipFactory(block=block)
    # Create Period in the project
    from tests._factories import PeriodFactory

    return PeriodFactory(project=project, program_internship=pi)


@pytest.mark.django_db
class TestEmailRecipientService:
    """Tests for EmailRecipientService functionality."""

    def test_get_recipients_students_by_block(self, project, student_in_block, block):
        """Test students are filtered by block_ids."""
        filters = EmailPlanFilters(target_type="students", block_ids=[block.id])
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert student_in_block.user in recipients

    def test_get_recipients_students_wrong_block(self, project, student_in_block):
        """Test students excluded if block doesn't match."""
        other_block = ProgramBlockFactory(program=project.program)
        filters = EmailPlanFilters(target_type="students", block_ids=[other_block.id])
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert len(recipients) == 0

    def test_get_recipients_students_with_internship(self, project, student_in_block, internship_period):
        """Test students with internship filtered by period."""
        # Create internship
        InternshipFactory(
            student=student_in_block, project=project, period=internship_period, status=Internship.DEFINITIVE
        )

        filters = EmailPlanFilters(target_type="students_with_internship", period_ids=[internship_period.id])
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert student_in_block.user in recipients

    def test_get_recipients_students_with_internship_wrong_period(self, project, student_in_block, internship_period):
        """Test students with internship excluded if period mismatch."""
        InternshipFactory(student=student_in_block, project=project, period=internship_period)

        # Another period
        from tests._factories import PeriodFactory

        other_pi = ProgramInternshipFactory(block=internship_period.program_internship.block)
        other_period = PeriodFactory(project=project, program_internship=other_pi)

        filters = EmailPlanFilters(target_type="students_with_internship", period_ids=[other_period.id])
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert len(recipients) == 0

    def test_get_recipients_contacts(self, project):
        """Test general contacts (Mentor/Admin) without period."""
        # Place Admin
        place = PlaceFactory()
        ProjectPlaceFactory(project=project, place=place)
        # Explicitly set is_mentor=False for pure admin context to avoid ambiguity
        admin_contact = ContactFactory(place=place, is_admin=True, is_mentor=False)
        # Mentor
        mentor_contact = ContactFactory(place=place, is_mentor=True, is_admin=False)
        # Link mentor to internship so they are "in" the project
        internship = InternshipFactory(project=project)
        MentorFactory(internship=internship, user=mentor_contact.user)

        # 1. Admin
        filters = EmailPlanFilters(target_type="contacts", contact_types=["admin"])
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert admin_contact.user in recipients
        assert mentor_contact.user not in recipients

        # 2. Mentor
        filters = EmailPlanFilters(target_type="contacts", contact_types=["mentor"])
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert mentor_contact.user in recipients
        assert admin_contact.user not in recipients

    def test_get_recipients_contacts_with_availability(self, project, internship_period):
        """Test contacts of places available in period."""
        place = PlaceFactory()
        pp = ProjectPlaceFactory(project=project, place=place)
        # Setup availability
        ProjectPlaceAvailabilityFactory(project_place=pp, period=internship_period, min=1, max=2)

        admin_contact = ContactFactory(place=place, is_admin=True)

        # Filter by period
        filters = EmailPlanFilters(target_type="contacts_with_availability", period_ids=[internship_period.id])
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert admin_contact.user in recipients

    def test_get_recipients_contacts_with_availability_wrong_period(self, project, internship_period):
        """Test contacts of places NOT available in period."""
        place = PlaceFactory()
        pp = ProjectPlaceFactory(project=project, place=place)
        # Avail is setup for internship_period
        ProjectPlaceAvailabilityFactory(project_place=pp, period=internship_period, min=1, max=2)

        admin_contact = ContactFactory(place=place, is_admin=True)

        # Create another period
        from tests._factories import PeriodFactory

        other_pi = ProgramInternshipFactory(block=internship_period.program_internship.block)
        other_period = PeriodFactory(project=project, program_internship=other_pi)

        filters = EmailPlanFilters(target_type="contacts_with_availability", period_ids=[other_period.id])
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert len(recipients) == 0

    def test_get_recipients_contacts_with_internship(self, project, internship_period):
        """Test contacts (Mentors) linked to internship in period."""
        place = PlaceFactory()
        mentor_contact = ContactFactory(place=place, is_mentor=True)

        # Internship in period
        internship = InternshipFactory(project=project, period=internship_period, status=Internship.DEFINITIVE)
        MentorFactory(internship=internship, user=mentor_contact.user)

        filters = EmailPlanFilters(
            target_type="contacts_with_internship", period_ids=[internship_period.id], contact_types=["mentor"]
        )
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert mentor_contact.user in recipients
