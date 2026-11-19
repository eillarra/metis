"""Tests for EmailRecipientService."""

from datetime import date

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from metis.models.emails import EmailPlanFilters
from metis.models.stages.internships import Internship
from metis.services.email_recipients import EmailRecipientService
from tests._factories import (
    ContactFactory,
    EvaluationFactory,
    EvaluationFormFactory,
    InternshipFactory,
    MentorFactory,
    PlaceFactory,
    ProgramBlockFactory,
    ProgramInternshipFactory,
    ProjectFactory,
    ProjectPlaceAvailabilityFactory,
    ProjectPlaceFactory,
    ProjectSupervisorFactory,
    StudentFactory,
)
from tests._fixtures.forms.evaluations import get_audio_internship_evaluation_form_klinisch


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


@pytest.fixture
def self_evaluation_form(project):
    """Return an evaluation form that supports self-evaluations."""
    return EvaluationFormFactory(
        project=project, has_self_evaluations=True, form_definition=get_audio_internship_evaluation_form_klinisch()
    )


@pytest.fixture
def student_with_approved_self_evaluation(project, block, internship_period, self_evaluation_form):
    """Return a student in the period whose internship has an approved self-evaluation."""
    student = StudentFactory(project=project, block=block)
    internship = InternshipFactory(
        student=student, project=project, period=internship_period, status=Internship.DEFINITIVE
    )
    EvaluationFactory(internship=internship, form=self_evaluation_form, is_self_evaluation=True, is_approved=True)
    return student


def _add_place_with_admin(project, period, internships: int = 1):
    """Add a new place with an admin contact and definitive internships. Returns the admin user."""
    project_place = ProjectPlaceFactory(project=project)
    admin_contact = ContactFactory(place=project_place.place, is_admin=True, is_mentor=False)
    for _ in range(internships):
        InternshipFactory(project=project, period=period, project_place=project_place, status=Internship.DEFINITIVE)
    return admin_contact.user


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

    def test_get_recipients_students_with_internship_context_query_count(self, project, block, internship_period):
        """Regression test: the internship context is not looked up student by student."""
        filters = EmailPlanFilters(target_type="students_with_internship", period_ids=[internship_period.id])

        def add_students(count: int) -> None:
            for _ in range(count):
                student = StudentFactory(project=project, block=block)
                InternshipFactory(
                    student=student, project=project, period=internship_period, status=Internship.DEFINITIVE
                )

        def count_queries() -> int:
            with CaptureQueriesContext(connection) as queries:
                EmailRecipientService.get_recipients_with_context(project, filters)
            return len(queries)

        add_students(2)
        queries_for_few = count_queries()
        add_students(3)
        queries_for_many = count_queries()

        assert queries_for_few > 0
        assert queries_for_many == queries_for_few

    def test_get_recipients_students_with_internship_context_uses_most_recent_internship(
        self, project, block, internship_period
    ):
        """Test the context carries the most recent internship of the student."""
        student = StudentFactory(project=project, block=block)
        InternshipFactory(
            student=student,
            project=project,
            period=internship_period,
            status=Internship.DEFINITIVE,
            start_date=date(2025, 1, 1),
            end_date=date(2025, 2, 1),
        )
        recent = InternshipFactory(
            student=student,
            project=project,
            period=internship_period,
            status=Internship.DEFINITIVE,
            start_date=date(2025, 3, 1),
            end_date=date(2025, 4, 1),
        )

        filters = EmailPlanFilters(target_type="students_with_internship", period_ids=[internship_period.id])
        contexts = EmailRecipientService.get_recipients_with_context(project, filters)

        assert [(ctx.user, ctx.internship) for ctx in contexts] == [(student.user, recent)]

    def test_get_recipients_students_with_internship_missing_self_evaluation_false_does_not_filter(
        self, project, student_in_block, student_with_approved_self_evaluation, internship_period
    ):
        """Regression test: a False flag must not narrow recipients to approved self-evaluations."""
        InternshipFactory(
            student=student_in_block, project=project, period=internship_period, status=Internship.DEFINITIVE
        )

        filters = EmailPlanFilters(
            target_type="students_with_internship",
            period_ids=[internship_period.id],
            missing_self_evaluation=False,
        )
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {student_in_block.user, student_with_approved_self_evaluation.user}

    def test_get_recipients_students_with_internship_missing_self_evaluation_none_does_not_filter(
        self, project, student_in_block, student_with_approved_self_evaluation, internship_period
    ):
        """Test that an unset flag does not narrow recipients."""
        InternshipFactory(
            student=student_in_block, project=project, period=internship_period, status=Internship.DEFINITIVE
        )

        filters = EmailPlanFilters(
            target_type="students_with_internship",
            period_ids=[internship_period.id],
            missing_self_evaluation=None,
        )
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {student_in_block.user, student_with_approved_self_evaluation.user}

    def test_get_recipients_students_with_internship_missing_self_evaluation_true_narrows(
        self, project, student_in_block, student_with_approved_self_evaluation, internship_period
    ):
        """Test that a True flag excludes students with an approved self-evaluation."""
        InternshipFactory(
            student=student_in_block, project=project, period=internship_period, status=Internship.DEFINITIVE
        )

        filters = EmailPlanFilters(
            target_type="students_with_internship",
            period_ids=[internship_period.id],
            missing_self_evaluation=True,
        )
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {student_in_block.user}

    def test_get_recipients_students_with_internship_missing_self_evaluation_true_keeps_other_evaluations(
        self, project, block, internship_period, self_evaluation_form
    ):
        """Test that a True flag keeps students whose evaluation is unapproved or not a self-evaluation."""
        unapproved_student = StudentFactory(project=project, block=block)
        unapproved_internship = InternshipFactory(
            student=unapproved_student, project=project, period=internship_period, status=Internship.DEFINITIVE
        )
        EvaluationFactory(
            internship=unapproved_internship, form=self_evaluation_form, is_self_evaluation=True, is_approved=False
        )
        place_student = StudentFactory(project=project, block=block)
        place_internship = InternshipFactory(
            student=place_student, project=project, period=internship_period, status=Internship.DEFINITIVE
        )
        EvaluationFactory(
            internship=place_internship, form=self_evaluation_form, is_self_evaluation=False, is_approved=True
        )

        filters = EmailPlanFilters(
            target_type="students_with_internship",
            period_ids=[internship_period.id],
            missing_self_evaluation=True,
        )
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {unapproved_student.user, place_student.user}

    def test_get_recipients_students_with_internship_missing_self_evaluation_true_checks_one_evaluation(
        self, project, block, internship_period, self_evaluation_form
    ):
        """Regression test: an unapproved self-evaluation and an approved place evaluation still count as missing."""
        student = StudentFactory(project=project, block=block)
        internship = InternshipFactory(
            student=student, project=project, period=internship_period, status=Internship.DEFINITIVE
        )
        EvaluationFactory(internship=internship, form=self_evaluation_form, is_self_evaluation=True, is_approved=False)
        EvaluationFactory(
            internship=internship, form=self_evaluation_form, intermediate=1, is_self_evaluation=False, is_approved=True
        )

        filters = EmailPlanFilters(
            target_type="students_with_internship",
            period_ids=[internship_period.id],
            missing_self_evaluation=True,
        )
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {student.user}

    def test_get_recipients_students_with_internship_missing_self_evaluation_true_ignores_internship_without_student(
        self, project, block, internship_period, self_evaluation_form
    ):
        """Test that an internship without a student does not empty the recipients."""
        student = StudentFactory(project=project, block=block)
        InternshipFactory(student=student, project=project, period=internship_period, status=Internship.DEFINITIVE)
        orphan_internship = InternshipFactory(
            student=None, project=project, period=internship_period, status=Internship.DEFINITIVE
        )
        EvaluationFactory(
            internship=orphan_internship, form=self_evaluation_form, is_self_evaluation=True, is_approved=True
        )

        filters = EmailPlanFilters(
            target_type="students_with_internship",
            period_ids=[internship_period.id],
            missing_self_evaluation=True,
        )
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {student.user}

    def test_get_recipients_students_with_internship_missing_self_evaluation_true_excludes_other_period_approval(
        self, project, block, student_in_block, internship_period, self_evaluation_form
    ):
        """Test that an approved self-evaluation in another period still excludes the student."""
        from tests._factories import PeriodFactory

        other_pi = ProgramInternshipFactory(block=internship_period.program_internship.block)
        other_period = PeriodFactory(project=project, program_internship=other_pi)
        InternshipFactory(
            student=student_in_block, project=project, period=internship_period, status=Internship.DEFINITIVE
        )
        approved_internship = InternshipFactory(
            student=student_in_block, project=project, period=other_period, status=Internship.DEFINITIVE
        )
        EvaluationFactory(
            internship=approved_internship, form=self_evaluation_form, is_self_evaluation=True, is_approved=True
        )
        control_student = StudentFactory(project=project, block=block)
        InternshipFactory(
            student=control_student, project=project, period=internship_period, status=Internship.DEFINITIVE
        )

        filters = EmailPlanFilters(
            target_type="students_with_internship",
            period_ids=[internship_period.id],
            missing_self_evaluation=True,
        )
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {control_student.user}

    def test_get_recipients_students_with_internship_missing_self_evaluation_true_excludes_other_project_approval(
        self, project, block, student_in_block, internship_period
    ):
        """Test that an approved self-evaluation in another project still excludes the student."""
        from tests._factories import PeriodFactory

        InternshipFactory(
            student=student_in_block, project=project, period=internship_period, status=Internship.DEFINITIVE
        )
        other_project = ProjectFactory()
        other_block = ProgramBlockFactory(program=other_project.program)
        other_student = StudentFactory(project=other_project, block=other_block, user=student_in_block.user)
        other_period = PeriodFactory(
            project=other_project, program_internship=ProgramInternshipFactory(block=other_block)
        )
        approved_internship = InternshipFactory(
            student=other_student, project=other_project, period=other_period, status=Internship.DEFINITIVE
        )
        form = EvaluationFormFactory(
            project=other_project,
            has_self_evaluations=True,
            form_definition=get_audio_internship_evaluation_form_klinisch(),
        )
        EvaluationFactory(internship=approved_internship, form=form, is_self_evaluation=True, is_approved=True)
        control_student = StudentFactory(project=project, block=block)
        InternshipFactory(
            student=control_student, project=project, period=internship_period, status=Internship.DEFINITIVE
        )

        filters = EmailPlanFilters(
            target_type="students_with_internship",
            period_ids=[internship_period.id],
            missing_self_evaluation=True,
        )
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {control_student.user}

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

        ContactFactory(place=place, is_admin=True)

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

    def test_get_recipients_contacts_with_internship_admins(self, project, internship_period):
        """Test only the admins of the places with an internship in period are included."""
        project_place = ProjectPlaceFactory(project=project)
        admin_contact = ContactFactory(place=project_place.place, is_admin=True, is_mentor=False)
        ContactFactory(place=project_place.place, is_admin=False, is_mentor=True)
        internship = InternshipFactory(
            project=project, period=internship_period, project_place=project_place, status=Internship.DEFINITIVE
        )
        # a place without internship
        ContactFactory(place=ProjectPlaceFactory(project=project).place, is_admin=True)

        filters = EmailPlanFilters(
            target_type="contacts_with_internship", period_ids=[internship_period.id], contact_types=["admin"]
        )
        [context] = EmailRecipientService.get_recipients_with_context(project, filters)
        assert context.user == admin_contact.user
        assert context.student == internship.student
        assert context.internship == internship
        assert context.place == project_place.place

    def test_get_recipients_contacts_with_internship_admins_shared_place(self, project, internship_period):
        """Test an admin is notified for each of the internships at its place."""
        project_place = ProjectPlaceFactory(project=project)
        admin_contact = ContactFactory(place=project_place.place, is_admin=True, is_mentor=False)
        internships = [
            InternshipFactory(
                project=project, period=internship_period, project_place=project_place, status=Internship.DEFINITIVE
            )
            for _ in range(2)
        ]

        filters = EmailPlanFilters(
            target_type="contacts_with_internship", period_ids=[internship_period.id], contact_types=["admin"]
        )
        contexts = EmailRecipientService.get_recipients_with_context(project, filters)
        assert {(ctx.user, ctx.student, ctx.internship, ctx.place) for ctx in contexts} == {
            (admin_contact.user, internship.student, internship, project_place.place) for internship in internships
        }
        assert EmailRecipientService.get_recipients(project, filters) == [admin_contact.user]

    def test_get_recipients_contacts_with_internship_admins_skips_internship_without_place(
        self, project, internship_period
    ):
        """Test internships that are not linked to a place have no admins to notify."""
        InternshipFactory(project=project, period=internship_period, project_place=None, status=Internship.DEFINITIVE)

        filters = EmailPlanFilters(
            target_type="contacts_with_internship", period_ids=[internship_period.id], contact_types=["admin"]
        )
        assert EmailRecipientService.get_recipients(project, filters) == []

    def test_get_recipients_contacts_with_internship_admins_query_count(self, project, internship_period):
        """Regression test for METIS-BACKEND-8P: the admins are not looked up place by place."""
        filters = EmailPlanFilters(
            target_type="contacts_with_internship", period_ids=[internship_period.id], contact_types=["admin"]
        )

        def count_queries() -> int:
            with CaptureQueriesContext(connection) as queries:
                EmailRecipientService.get_recipients(project, filters)
            return len(queries)

        admins = [_add_place_with_admin(project, internship_period, internships=2) for _ in range(2)]
        queries_for_few = count_queries()
        admins += [_add_place_with_admin(project, internship_period, internships=2) for _ in range(3)]
        queries_for_many = count_queries()

        assert queries_for_many == queries_for_few
        assert set(EmailRecipientService.get_recipients(project, filters)) == set(admins)

    def test_get_recipients_contacts_defaults_to_mentors_and_admins(self, project):
        """Test a plan without contact types reaches both mentors and admins."""
        mentor = ContactFactory(place=ProjectPlaceFactory(project=project).place, is_mentor=True, is_admin=False)
        admin = ContactFactory(place=ProjectPlaceFactory(project=project).place, is_mentor=False, is_admin=True)

        filters = EmailPlanFilters(target_type="contacts")
        recipients = EmailRecipientService.get_recipients(project, filters)

        assert set(recipients) == {mentor.user, admin.user}

    def test_get_recipients_contacts_cross_project_admin_role(self, project):
        """Test that a contact role only counts for a contact at a place in the project."""
        place_a = PlaceFactory()
        ProjectPlaceFactory(project=project, place=place_a)
        admin_contact = ContactFactory(place=place_a, is_admin=True, is_mentor=False)
        plain_contact = ContactFactory(place=place_a, is_admin=False, is_mentor=False)

        other_project = ProjectFactory()
        place_b = PlaceFactory()
        ProjectPlaceFactory(project=other_project, place=place_b)
        ContactFactory(place=place_b, user=plain_contact.user, is_admin=True, is_mentor=False)

        filters = EmailPlanFilters(target_type="contacts", contact_types=["admin"])
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {admin_contact.user}

    def test_get_recipients_contacts_with_availability_cross_project_admin_role(self, project, internship_period):
        """Test that a contact role only counts for a contact at an available place in the project."""
        place_a = PlaceFactory()
        project_place_a = ProjectPlaceFactory(project=project, place=place_a)
        ProjectPlaceAvailabilityFactory(project_place=project_place_a, period=internship_period, min=1, max=2)
        admin_contact = ContactFactory(place=place_a, is_admin=True, is_mentor=False)
        plain_contact = ContactFactory(place=place_a, is_admin=False, is_mentor=False)

        other_project = ProjectFactory()
        place_b = PlaceFactory()
        ProjectPlaceFactory(project=other_project, place=place_b)
        ContactFactory(place=place_b, user=plain_contact.user, is_admin=True, is_mentor=False)

        filters = EmailPlanFilters(
            target_type="contacts_with_availability", period_ids=[internship_period.id], contact_types=["admin"]
        )
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {admin_contact.user}

    def test_get_recipients_contacts_cross_project_mentor_role(self, project):
        """Test that a contact role only counts for a contact at a place in the project."""
        place_a = PlaceFactory()
        ProjectPlaceFactory(project=project, place=place_a)
        mentor_contact = ContactFactory(place=place_a, is_admin=False, is_mentor=True)
        admin_contact = ContactFactory(place=place_a, is_admin=True, is_mentor=False)

        other_project = ProjectFactory()
        place_b = PlaceFactory()
        ProjectPlaceFactory(project=other_project, place=place_b)
        ContactFactory(place=place_b, user=admin_contact.user, is_admin=False, is_mentor=True)

        filters = EmailPlanFilters(target_type="contacts", contact_types=["mentor"])
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {mentor_contact.user}

    def test_get_recipients_contacts_with_availability_role_at_available_place(self, project, internship_period):
        """Test that a contact role only counts for a contact at a place available in the period."""
        from tests._factories import PeriodFactory

        other_pi = ProgramInternshipFactory(block=internship_period.program_internship.block)
        other_period = PeriodFactory(project=project, program_internship=other_pi)

        place_a = PlaceFactory()
        project_place_a = ProjectPlaceFactory(project=project, place=place_a)
        ProjectPlaceAvailabilityFactory(project_place=project_place_a, period=other_period, min=1, max=2)
        place_b = PlaceFactory()
        project_place_b = ProjectPlaceFactory(project=project, place=place_b)
        ProjectPlaceAvailabilityFactory(project_place=project_place_b, period=internship_period, min=1, max=2)

        admin_at_a = ContactFactory(place=place_a, is_admin=True, is_mentor=False)
        ContactFactory(place=place_b, user=admin_at_a.user, is_admin=False, is_mentor=False)
        admin_at_b = ContactFactory(place=place_b, is_admin=True, is_mentor=False)

        filters = EmailPlanFilters(
            target_type="contacts_with_availability", period_ids=[internship_period.id], contact_types=["admin"]
        )
        recipients = EmailRecipientService.get_recipients(project, filters)
        assert set(recipients) == {admin_at_b.user}

    def test_get_recipients_custom_recipient_outside_project_is_excluded(self, project, t_random_user):
        """A named user outside the project is not a recipient."""
        filters = EmailPlanFilters(target_type="students", custom_recipient_ids=[t_random_user.id])
        assert EmailRecipientService.get_recipients(project, filters) == []

    def test_get_recipients_custom_recipient_office_member_is_excluded(self, t_project, t_office_member):
        """An office member is not part of the project's audience, not even in the same education."""
        filters = EmailPlanFilters(target_type="students", custom_recipient_ids=[t_office_member.id])
        assert EmailRecipientService.get_recipients(t_project, filters) == []

    def test_get_recipients_custom_recipient_project_student_is_included(self, project, student_in_block):
        """A named student of the project is a recipient."""
        filters = EmailPlanFilters(target_type="students", custom_recipient_ids=[student_in_block.user.id])
        assert student_in_block.user in EmailRecipientService.get_recipients(project, filters)

    def test_get_recipients_custom_recipient_inactive_student_is_included(self, project):
        """A named student is chosen on purpose, so an inactive one is a recipient too."""
        student = StudentFactory(project=project, is_active=False)
        filters = EmailPlanFilters(target_type="students", custom_recipient_ids=[student.user.id])
        assert student.user in EmailRecipientService.get_recipients(project, filters)

    def test_get_recipients_custom_recipient_contact_at_two_places_is_one_recipient(self, project):
        """A contact at two places of the project is one recipient with one context."""
        place_a = PlaceFactory()
        place_b = PlaceFactory()
        ProjectPlaceFactory(project=project, place=place_a)
        ProjectPlaceFactory(project=project, place=place_b)
        contact = ContactFactory(place=place_a, is_admin=True, is_mentor=False)
        ContactFactory(place=place_b, user=contact.user, is_admin=True, is_mentor=False)

        filters = EmailPlanFilters(
            target_type="contacts", contact_types=["admin"], custom_recipient_ids=[contact.user.id]
        )
        contexts = EmailRecipientService.get_recipients_with_context(project, filters)
        assert len(contexts) == 1
        assert contexts[0].user == contact.user

    def test_get_recipients_custom_recipient_contact_place_is_the_qualifying_one(self, project):
        """The place of a named contact is the place of the contact row that qualifies it."""
        place_admin = PlaceFactory()
        place_plain = PlaceFactory()
        ProjectPlaceFactory(project=project, place=place_admin)
        ProjectPlaceFactory(project=project, place=place_plain)
        contact = ContactFactory(place=place_admin, is_admin=True, is_mentor=False)
        ContactFactory(place=place_plain, user=contact.user, is_admin=False, is_mentor=False)

        filters = EmailPlanFilters(
            target_type="contacts", contact_types=["admin"], custom_recipient_ids=[contact.user.id]
        )
        [context] = EmailRecipientService.get_recipients_with_context(project, filters)
        assert context.place == place_admin

    def test_get_recipients_custom_recipient_project_contact_is_included(self, project):
        """A named contact of a place in the project is a recipient."""
        place = PlaceFactory()
        ProjectPlaceFactory(project=project, place=place)
        admin_contact = ContactFactory(place=place, is_admin=True, is_mentor=False)
        filters = EmailPlanFilters(
            target_type="contacts", contact_types=["admin"], custom_recipient_ids=[admin_contact.user.id]
        )
        assert admin_contact.user in EmailRecipientService.get_recipients(project, filters)

    def test_get_recipients_custom_recipient_contact_of_another_project_is_excluded(self, project):
        """A named contact of a place outside the project is no recipient."""
        place = PlaceFactory()
        ProjectPlaceFactory(project=ProjectFactory(), place=place)
        admin_contact = ContactFactory(place=place, is_admin=True, is_mentor=False)
        filters = EmailPlanFilters(
            target_type="contacts", contact_types=["admin"], custom_recipient_ids=[admin_contact.user.id]
        )
        assert EmailRecipientService.get_recipients(project, filters) == []

    def test_get_recipients_custom_recipient_must_match_the_target_type(self, project, student_in_block):
        """A named student is no recipient of a plan that targets contacts."""
        filters = EmailPlanFilters(
            target_type="contacts", contact_types=["admin"], custom_recipient_ids=[student_in_block.user.id]
        )
        assert EmailRecipientService.get_recipients(project, filters) == []

    def test_get_recipients_custom_recipient_contacts_with_availability_without_period_is_excluded(self, project):
        """Without a period there is no availability to check, so there are no recipients."""
        place = PlaceFactory()
        ProjectPlaceFactory(project=project, place=place)
        admin_contact = ContactFactory(place=place, is_admin=True, is_mentor=False)
        filters = EmailPlanFilters(
            target_type="contacts_with_availability",
            contact_types=["admin"],
            custom_recipient_ids=[admin_contact.user.id],
        )
        assert EmailRecipientService.get_recipients(project, filters) == []

    def test_get_recipients_custom_recipient_project_supervisor_is_included(self, project):
        """A named supervisor of the project is a recipient."""
        supervisor = ProjectSupervisorFactory(project=project)
        filters = EmailPlanFilters(target_type="supervisors", custom_recipient_ids=[supervisor.user.id])
        assert supervisor.user in EmailRecipientService.get_recipients(project, filters)

    def test_get_recipients_custom_recipient_students_with_internship_gets_internship_context(
        self, project, student_in_block, internship_period
    ):
        """A named student with an internship gets that internship as context."""
        internship = InternshipFactory(
            student=student_in_block, project=project, period=internship_period, status=Internship.DEFINITIVE
        )
        filters = EmailPlanFilters(
            target_type="students_with_internship",
            period_ids=[internship_period.id],
            custom_recipient_ids=[student_in_block.user.id],
        )
        [context] = EmailRecipientService.get_recipients_with_context(project, filters)
        assert context.user == student_in_block.user
        assert context.internship == internship

    def test_get_recipients_custom_recipient_students_with_internship_without_internship_is_skipped(
        self, project, student_in_block
    ):
        """A named student without an internship is no recipient for that target type."""
        filters = EmailPlanFilters(
            target_type="students_with_internship",
            custom_recipient_ids=[student_in_block.user.id],
        )
        assert EmailRecipientService.get_recipients(project, filters) == []

    def test_get_recipients_custom_recipient_contacts_with_internship_gets_internship_context(
        self, project, internship_period
    ):
        """A named mentor gets the internship as context."""
        place = PlaceFactory()
        ProjectPlaceFactory(project=project, place=place)
        mentor_contact = ContactFactory(place=place, is_mentor=True, is_admin=False)
        internship = InternshipFactory(project=project, period=internship_period, status=Internship.DEFINITIVE)
        MentorFactory(internship=internship, user=mentor_contact.user)

        filters = EmailPlanFilters(
            target_type="contacts_with_internship",
            period_ids=[internship_period.id],
            contact_types=["mentor"],
            custom_recipient_ids=[mentor_contact.user.id],
        )
        [context] = EmailRecipientService.get_recipients_with_context(project, filters)
        assert context.user == mentor_contact.user
        assert context.internship == internship
        assert context.student == internship.student

    def test_get_recipients_custom_recipient_contacts_with_internship_admin_gets_place_context(
        self, project, internship_period
    ):
        """A named place admin gets the internship and its place as context."""
        place = PlaceFactory()
        project_place = ProjectPlaceFactory(project=project, place=place)
        admin_contact = ContactFactory(place=place, is_admin=True, is_mentor=False)
        internship = InternshipFactory(
            project=project,
            period=internship_period,
            project_place=project_place,
            status=Internship.DEFINITIVE,
        )

        filters = EmailPlanFilters(
            target_type="contacts_with_internship",
            period_ids=[internship_period.id],
            contact_types=["admin"],
            custom_recipient_ids=[admin_contact.user.id],
        )
        [context] = EmailRecipientService.get_recipients_with_context(project, filters)
        assert context.user == admin_contact.user
        assert context.internship == internship
        assert context.place == place

    def test_get_recipients_custom_empty_list_does_not_fall_back_to_group(self, project, student_in_block, block):
        """An empty override names nobody; it does not become the whole filtered group."""
        filters = EmailPlanFilters(target_type="students", block_ids=[block.id], custom_recipient_ids=[])

        assert EmailRecipientService.get_recipients(project, filters) == []

    def test_get_recipients_custom_student_of_another_project_is_excluded(self, project):
        """Even in the same education, a student of another project is excluded."""
        other_project = ProjectFactory(education=project.education)
        other_student = StudentFactory(project=other_project)
        filters = EmailPlanFilters(
            target_type="students",
            custom_recipient_ids=[other_student.user.id],
        )

        assert EmailRecipientService.get_recipients(project, filters) == []

    def test_get_recipients_supervisors_are_supported_as_a_group(self, project):
        """A supervisors target does not yield zero recipients."""
        supervisor = ProjectSupervisorFactory(project=project)
        filters = EmailPlanFilters(target_type="supervisors")

        assert supervisor.user in EmailRecipientService.get_recipients(project, filters)

    def test_get_recipients_custom_supervisor_is_supported(self, project):
        """A named supervisor of the project is a recipient."""
        supervisor = ProjectSupervisorFactory(project=project)
        filters = EmailPlanFilters(target_type="supervisors", custom_recipient_ids=[supervisor.user.id])

        assert supervisor.user in EmailRecipientService.get_recipients(project, filters)
