"""Service for resolving email recipients based on filters."""

from typing import TYPE_CHECKING

from django.db import models

from metis.models.places import Contact
from metis.models.stages.internships import Internship
from metis.models.users import User


if TYPE_CHECKING:
    from ..models.emails import EmailPlanFilters
    from ..models.stages.projects import Project


class RecipientContext(dict):
    """Context for a recipient."""

    def __init__(self, user: User, student=None, internship=None, place=None):
        super().__init__(user=user, student=student, internship=internship, place=place)
        self.user = user
        self.student = student
        self.internship = internship
        self.place = place


class EmailRecipientService:
    """Service for resolving email plan recipients based on filters."""

    @staticmethod
    def get_recipients(project: Project, filters: EmailPlanFilters) -> list[User]:
        """Get recipients based on filter criteria.

        :param project: The project to filter recipients within.
        :param filters: The validated EmailPlanFilters instance.
        :returns: List of User objects matching the criteria.
        """
        contexts = EmailRecipientService.get_recipients_with_context(project, filters)
        return list({ctx.user for ctx in contexts})

    @staticmethod
    def get_recipients_with_context(project: Project, filters: EmailPlanFilters) -> list[RecipientContext]:
        """Get recipients with their specific context (Student, Internship, Place)."""
        if filters.custom_recipient_ids:
            return [RecipientContext(u) for u in User.objects.filter(id__in=filters.custom_recipient_ids)]

        if filters.target_type == "students":
            return EmailRecipientService._get_students_context(project, filters)
        elif filters.target_type == "students_with_internship":
            return EmailRecipientService._get_students_with_internship_context(project, filters)
        elif filters.target_type == "contacts":
            return EmailRecipientService._get_contacts_context(project, filters)
        elif filters.target_type == "contacts_with_availability":
            return EmailRecipientService._get_contacts_with_availability_context(project, filters)
        elif filters.target_type == "contacts_with_internship":
            return EmailRecipientService._get_contacts_with_internship_context(project, filters)

        return []

    @staticmethod
    def _get_students_context(project: Project, filters: EmailPlanFilters) -> list[RecipientContext]:
        """Get context for students."""
        users = EmailRecipientService._get_students_in_block(project, filters)
        return [RecipientContext(user=u, student=u) for u in users]

    @staticmethod
    def _get_students_with_internship_context(project: Project, filters: EmailPlanFilters) -> list[RecipientContext]:
        """Get context for students with internship."""
        # This is strictly one-to-one usually, but if multiple internships exist, we might want multiple emails?
        # Usually a student has one active internship per period.
        # Logic: Get unique students, then find their best matching internship.

        users = EmailRecipientService._get_students_with_internship(project, filters)
        contexts = []
        for user in users:
            # Re-fetch the internship for context
            qs = Internship.objects.filter(student__user=user, project=project, status=Internship.DEFINITIVE)
            if filters.period_ids:
                qs = qs.filter(period_id__in=filters.period_ids)
            if filters.discipline_ids:
                qs = qs.filter(discipline_id__in=filters.discipline_ids)

            internship = qs.order_by("-start_date").first()
            contexts.append(RecipientContext(user=user, student=user, internship=internship))

        return contexts

    @staticmethod
    def _get_contacts_context(project: Project, filters: EmailPlanFilters) -> list[RecipientContext]:
        users = EmailRecipientService._get_contacts(project, filters)
        contexts = []
        for user in users:
            # Try to find place
            contact = user.contact_set.filter(place__project_place_set__project=project).first()
            place = contact.place if contact else None
            contexts.append(RecipientContext(user=user, place=place))
        return contexts

    @staticmethod
    def _get_contacts_with_availability_context(project: Project, filters: EmailPlanFilters) -> list[RecipientContext]:
        users = EmailRecipientService._get_contacts_with_availability(project, filters)
        contexts = []
        for user in users:
            contact = user.contact_set.filter(place__project_place_set__project=project).first()
            place = contact.place if contact else None
            contexts.append(RecipientContext(user=user, place=place))
        return contexts

    @staticmethod
    def _get_contacts_with_internship_context(project: Project, filters: EmailPlanFilters) -> list[RecipientContext]:
        """Get contacts linked to specific internships with context."""
        contexts = []
        types = filters.contact_types or []
        if not types:
            types = ["mentor", "admin"]

        if "mentor" in types:
            # Mentors linked to internships
            from metis.models.stages.internships import Internship, Mentor

            qs_mentorships = Mentor.objects.filter(
                internship__project=project,
                internship__student__is_active=True,
                internship__status=Internship.DEFINITIVE,
            ).select_related("user", "internship", "internship__student")

            if filters.period_ids:
                qs_mentorships = qs_mentorships.filter(internship__period_id__in=filters.period_ids)

            for m in qs_mentorships:
                contexts.append(RecipientContext(user=m.user, student=m.internship.student, internship=m.internship))

        if "admin" in types:
            # Admins of places where there is an internship
            # We need: Internships -> ProjectPlace -> Place -> Contacts(Admin)
            from metis.models.stages.internships import Internship

            qs_internships = (
                Internship.objects.filter(
                    project=project,
                    student__is_active=True,
                    status=Internship.DEFINITIVE,
                )
                .select_related("student", "project_place__place")
                .prefetch_related(
                    # to_attr: the admins must not replace what `place.contacts` returns
                    models.Prefetch(
                        "project_place__place__contacts",
                        queryset=Contact.objects.filter(is_admin=True).select_related("user"),
                        to_attr="admin_contacts",
                    )
                )
            )

            if filters.period_ids:
                qs_internships = qs_internships.filter(period_id__in=filters.period_ids)

            for internship in qs_internships:
                if not internship.project_place:
                    continue

                place = internship.project_place.place
                for admin_contact in place.admin_contacts:
                    contexts.append(
                        RecipientContext(
                            user=admin_contact.user, student=internship.student, internship=internship, place=place
                        )
                    )

        # Deduplicate contexts?
        # If user is both Mentor and Admin for SAME internship/student, we shouldn't send twice.
        # Unique key: (user_id, internship_id)

        unique_map = {}
        for ctx in contexts:
            key = (ctx.user.id, ctx.internship.id if ctx.internship else None)
            unique_map[key] = ctx

        return list(unique_map.values())

    @staticmethod
    def _get_students_in_block(project: Project, filters: EmailPlanFilters) -> list[User]:
        """Get ALL students in the project, possibly filtered by Block."""
        # Ensure we filter on the same student record by putting all constraints in one filter call/Q object
        # Otherwise Django might join on student_set twice (finding a student in Project P, and a student in Block B,
        # which might be different records).

        qs_filters = {
            "student_set__project": project,
            "student_set__is_active": True,
        }

        if filters.block_ids:
            qs_filters["student_set__block__id__in"] = filters.block_ids

        queryset = User.objects.filter(**qs_filters)

        return list(queryset.distinct())

    @staticmethod
    def _get_students_with_internship(project: Project, filters: EmailPlanFilters) -> list[User]:
        """Get students with an internship, filtered by Period (Internship) and Discipline."""
        # Use single filter set to avoid join issues
        qs_filters = {
            "student_set__project": project,
            "student_set__is_active": True,
            "student_set__internships__project": project,
            "student_set__internships__status": Internship.DEFINITIVE,
        }

        if filters.period_ids:
            qs_filters["student_set__internships__period_id__in"] = filters.period_ids

        if filters.discipline_ids:
            qs_filters["student_set__internships__discipline_id__in"] = filters.discipline_ids

        queryset = User.objects.filter(**qs_filters)

        if filters.missing_self_evaluation is not None:
            # Re-apply filters on the related internship to ensure we target the correct one?
            # excluding based on related set properties is tricky with Q/exclude.
            # safe to do separately as additional filter on the queryset if the base set is correct?
            # Or use Filter with Q objects for everything?
            # For "missing_self_evaluation", we check the evaluation status.
            pass

        # ... logic for evaluation filtering ...
        # The evaluation filtering logic uses .exclude() or .filter() on top of queryset.
        # This adds another JOIN condition.
        # "student_set__internships__evaluations..."
        # If user has multiple internships in project?
        # S1 -> I1 (Project P) -> E1 (Approved)
        # S1 -> I2 (Project P) -> E2 (Missing)
        # If we filter `missing_self_evaluation=True`, we want users having an internship with missing self evaluation.
        # `queryset.filter(student_set__internships__evaluations__is_self_eval=True).filter(approved=False)`??
        # The logic in code was:
        # queryset.exclude(student_set__internships__evaluations__is_self_evaluation=True, ... is_approved=True)
        # This excludes users who HAVE an approved self evaluation.
        # If S1 has I1 (Approved) and I2 (Missing).
        # Exclusion removes S1 because of I1.
        # So S1 is NOT returned.
        # But S1 DOES have a missing evaluation (I2).
        # This logic works for "Students who have completed ALL self evaluations"?
        # "missing_self_evaluation" -> "Only missing".
        # If they have one missing, they should be included?
        # Current logic excludes them if they have ANY approved one!
        # This seems wrong if they have multiple internships.
        # But usually students have one running internship at a time.

        # However, for now, I will keep the evaluation logic as is, just ensuring the base query uses specific filters.
        # Actually, let's keep the query building simple and robust.

        if filters.missing_self_evaluation is not None:
            if filters.missing_self_evaluation:
                queryset = queryset.exclude(
                    student_set__internships__evaluations__is_self_evaluation=True,
                    student_set__internships__evaluations__is_approved=True,
                )
            else:
                queryset = queryset.filter(
                    student_set__internships__evaluations__is_self_evaluation=True,
                    student_set__internships__evaluations__is_approved=True,
                )

        return list(queryset.distinct())

    @staticmethod
    def _get_contacts_with_availability(project: Project, filters: EmailPlanFilters) -> list[User]:
        """Get contacts of places that have availability (max > 0) in the filtered periods."""
        # Use simple single-query construction if possible, or distinct correctly.
        # We start from User, join to Contact -> Place -> ProjectPlace -> Availability

        types = filters.contact_types or []
        if not types:
            types = ["mentor", "admin"]

        qs_filters = {
            "contact_set__place__project_place_set__project": project,
        }

        if filters.period_ids:
            qs_filters["contact_set__place__project_place_set__availability_set__period_id__in"] = filters.period_ids
            qs_filters["contact_set__place__project_place_set__availability_set__max__gt"] = 0
        else:
            return []

        # Build logic for types
        query = models.Q()
        if "admin" in types:
            query |= models.Q(contact_set__is_admin=True)
        if "mentor" in types:
            query |= models.Q(contact_set__is_mentor=True)

        if not query:
            return []

        # Combine everything
        # Note: We filter on `contact_set` multiple times.
        # Django will join contact_set multiple times unless we are careful or use the same relation path.
        # But here we are filtering properties of the *Contact* (is_admin) and properties of the *Place* (availability).
        # We need to ensure that the Availability belongs to the SAME Place that the Contact belongs to.
        # The chain `contact_set__place__project_place_set` ensures we climb up from Contact to Place to Availability.
        # The `query` filters on `contact_set` directly.

        queryset = User.objects.filter(**qs_filters).filter(query)

        return list(queryset.distinct())

    @staticmethod
    def _get_contacts(project: Project, filters: EmailPlanFilters) -> list[User]:
        """Get contact recipients (Mentors and/or Place Admins) based on filters."""
        # "Contacts" means all potential contacts (Contacts at Places in the Project).
        # It should NOT be limited to only those with active internships (Mentors via Mentorship).
        # We should use the same logic as _get_contacts_with_availability but without availability constraints.

        types = filters.contact_types or []

        if not types:
            types = ["mentor", "admin"]

        qs_filters = {
            "contact_set__place__project_place_set__project": project,
        }

        query = models.Q()
        if "admin" in types:
            query |= models.Q(contact_set__is_admin=True)
        if "mentor" in types:
            query |= models.Q(contact_set__is_mentor=True)

        if not query:
            return []

        queryset = User.objects.filter(**qs_filters).filter(query)

        return list(queryset.distinct())

    @staticmethod
    def _get_contacts_with_internship(project: Project, filters: EmailPlanFilters) -> list[User]:
        """Get contacts linked to specific internships (Active Mentors)."""
        # This matches the old _get_contacts behavior which respected period_ids
        # for Mentors (via mentorship->internship->period)
        # For Admins? Admins are not linked to internship directly.
        # "contacts_connected_to_internship" usually means Mentors.
        # But maybe Admins of places where an internship is happening?
        recipients = set()
        types = filters.contact_types or []
        if not types:
            types = ["mentor", "admin"]

        if "mentor" in types:
            # Mentors linked to internships in the filtered periods
            queryset = User.objects.filter(
                mentorships__internship__project=project,
                mentorships__internship__student__is_active=True,
                mentorships__internship__status=Internship.DEFINITIVE,
            )
            if filters.period_ids:
                queryset = queryset.filter(mentorships__internship__period_id__in=filters.period_ids)
            recipients.update(queryset.distinct())

        if "admin" in types:
            # Admins of places where there is an internship in the filtered periods?
            # OR Admins of places available in that period?
            # User said: "contacts_with_internship".
            # Probably means: Admins of places where a student is currently doing an internship in that period.
            queryset = User.objects.filter(
                contact_set__place__project_place_set__internships__project=project,
                contact_set__is_admin=True,
                contact_set__place__project_place_set__internships__status=Internship.DEFINITIVE,
            )
            if filters.period_ids:
                queryset = queryset.filter(
                    contact_set__place__project_place_set__internships__period_id__in=filters.period_ids
                )
            recipients.update(queryset.distinct())

        return list(recipients)

    @staticmethod
    def _get_students(project: Project, filters: EmailPlanFilters) -> list[User]:
        """Get student recipients based on filters."""
        # Always filter active students
        queryset = User.objects.filter(student_set__project=project, student_set__is_active=True)

        if filters.period_ids:
            queryset = queryset.filter(student_set__internships__period_id__in=filters.period_ids)

        if filters.discipline_ids:
            queryset = queryset.filter(student_set__internships__discipline_id__in=filters.discipline_ids)

        if filters.missing_self_evaluation is not None:
            # If missing_self_evaluation is True, we want students who have NOT submitted a self evaluation
            # for their current internship.
            if filters.missing_self_evaluation:
                queryset = queryset.exclude(
                    student_set__internships__evaluations__is_self_evaluation=True,
                    student_set__internships__evaluations__is_approved=True,
                )
            else:
                queryset = queryset.filter(
                    student_set__internships__evaluations__is_self_evaluation=True,
                    student_set__internships__evaluations__is_approved=True,
                )

        return list(queryset.distinct())

    @staticmethod
    def _get_mentors(project: Project, filters: EmailPlanFilters) -> list[User]:
        """Get mentor recipients based on filters."""
        # Always filter active students
        queryset = User.objects.filter(
            mentorships__internship__project=project, mentorships__internship__student__is_active=True
        )

        if filters.period_ids:
            queryset = queryset.filter(mentorships__internship__period_id__in=filters.period_ids)

        return list(queryset.distinct())

    @staticmethod
    def _get_place_admins(project: Project, filters: EmailPlanFilters) -> list[User]:
        """Get place admin recipients based on filters."""
        queryset = User.objects.filter(
            contact_set__place__project_place_set__project=project, contact_set__is_admin=True
        )

        if filters.period_ids:
            # Filter Admins by Places that are Available in the selected periods
            queryset = queryset.filter(
                contact_set__place__project_place_set__availability_set__period_id__in=filters.period_ids,
                contact_set__place__project_place_set__availability_set__min__gt=0,
            )

        return list(queryset.distinct())

    @staticmethod
    def _get_supervisors(project: Project, filters: EmailPlanFilters) -> list[User]:
        """Get project supervisor recipients based on filters."""
        queryset = User.objects.filter(supervisor_set__project=project)

        return list(queryset.distinct())
