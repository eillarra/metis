"""Service for resolving email recipients based on filters."""

from typing import TYPE_CHECKING

from django.db import models

from metis.models.places import Contact
from metis.models.stages.evaluations import Evaluation
from metis.models.stages.internships import Internship, Mentor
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
        if filters.custom_recipient_ids is not None:
            return EmailRecipientService._get_custom_recipients_context(project, filters)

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
        elif filters.target_type == "supervisors":
            return EmailRecipientService._get_supervisors_context(project, filters)

        return []

    @staticmethod
    def _get_audience_scope(project: Project, filters: EmailPlanFilters) -> models.QuerySet | None:
        """Get the users that the plan's target type denotes within the project.

        A plan may only reach the people of its own project, and only the kind of
        people its target type denotes: its students, the contacts of its places or
        its supervisors. The scope is one filter() call, so a relation is never
        joined twice and the role of a contact binds to the place of that same
        contact.

        :param project: The project to scope the audience to.
        :param filters: The validated EmailPlanFilters instance.
        :returns: The users of the project's audience, or None for an unknown target type.
        """
        target_type = filters.target_type

        if target_type in ("students", "students_with_internship"):
            # Membership only: an explicitly named student is chosen on purpose, so the
            # activity filter of the group path does not apply here. distinct: a student
            # in several blocks of the project is one recipient.
            return User.objects.filter(student_set__project=project).distinct()

        if target_type in ("contacts", "contacts_with_availability", "contacts_with_internship"):
            types = filters.contact_types or ["mentor", "admin"]
            if not types:
                return None

            query = models.Q()
            if "admin" in types:
                # A contact row at a place of the project, same row as its role.
                admin_q = models.Q(
                    contact_set__is_admin=True,
                    contact_set__place__project_place_set__project=project,
                )
                if target_type == "contacts_with_availability":
                    if not filters.period_ids:
                        # Without a period there is no availability to check, so
                        # the group path has no recipients either.
                        return None
                    admin_q &= models.Q(
                        contact_set__place__project_place_set__availability_set__period_id__in=filters.period_ids,
                        contact_set__place__project_place_set__availability_set__max__gt=0,
                    )
                query |= admin_q

            if "mentor" in types:
                if target_type == "contacts_with_internship":
                    # Mentors are tracked on internships, so this mirrors the group
                    # path; a mentor need not carry a Contact row.
                    mentor_q = models.Q(
                        mentorships__internship__project=project,
                        mentorships__internship__status=Internship.DEFINITIVE,
                    )
                    if filters.period_ids:
                        mentor_q &= models.Q(mentorships__internship__period_id__in=filters.period_ids)
                    query |= mentor_q
                else:
                    mentor_q = models.Q(
                        contact_set__is_mentor=True,
                        contact_set__place__project_place_set__project=project,
                    )
                    if target_type == "contacts_with_availability":
                        if not filters.period_ids:
                            return None
                        mentor_q &= models.Q(
                            contact_set__place__project_place_set__availability_set__period_id__in=filters.period_ids,
                            contact_set__place__project_place_set__availability_set__max__gt=0,
                        )
                    query |= mentor_q

            if not query:
                return None
            # distinct: a contact at several places of the project is one recipient.
            return User.objects.filter(query).distinct()

        if target_type == "supervisors":
            return User.objects.filter(supervisor_set__project=project).distinct()

        return None

    @staticmethod
    def _get_audience_users(project: Project, filters: EmailPlanFilters) -> list[User]:
        """Get the named users that are part of the project's audience.

        Names outside that scope are dropped, so a plan can never reach a user of
        another education.

        :param project: The project to scope the recipients to.
        :param filters: The validated EmailPlanFilters instance.
        :returns: The named users that are part of the project's audience.
        """
        if not filters.custom_recipient_ids:
            return []

        scope = EmailRecipientService._get_audience_scope(project, filters)
        if scope is None:
            return []

        return list(scope.filter(id__in=filters.custom_recipient_ids))

    @staticmethod
    def _get_custom_recipients_context(project: Project, filters: EmailPlanFilters) -> list[RecipientContext]:
        """Get the context of the explicitly named recipients.

        The named recipients must belong to the project's audience for the plan's
        target type, and their context is filled with the data of that type, so the
        plan can be rendered for them.

        :param project: The project the plan belongs to.
        :param filters: The validated EmailPlanFilters instance.
        :returns: One RecipientContext per named recipient that is in scope.
        """
        users = EmailRecipientService._get_audience_users(project, filters)
        if not users:
            return []

        target_type = filters.target_type
        if target_type == "students_with_internship":
            return EmailRecipientService._get_custom_student_internship_contexts(project, filters, users)
        if target_type == "contacts_with_internship":
            return EmailRecipientService._get_custom_contact_internship_contexts(project, filters, users)
        if target_type in ("contacts", "contacts_with_availability"):
            return EmailRecipientService._get_custom_contact_contexts(project, filters, users)
        if target_type == "students":
            return [RecipientContext(user=user, student=user) for user in users]
        return [RecipientContext(user=user) for user in users]

    @staticmethod
    def _get_custom_contact_contexts(
        project: Project, filters: EmailPlanFilters, users: list[User]
    ) -> list[RecipientContext]:
        """Get the context of the named contacts.

        The place of a contact is the place of the contact row that qualifies it:
        the same role, and for an availability target the same available place.

        :param project: The project the plan belongs to.
        :param filters: The validated EmailPlanFilters instance.
        :param users: The named recipients.
        :returns: One RecipientContext per named contact.
        """
        types = filters.contact_types or ["mentor", "admin"]

        role = models.Q()
        if "admin" in types:
            role |= models.Q(is_admin=True)
        if "mentor" in types:
            role |= models.Q(is_mentor=True)

        qs_filters = {"place__project_place_set__project": project}
        if filters.target_type == "contacts_with_availability" and filters.period_ids:
            qs_filters["place__project_place_set__availability_set__period_id__in"] = filters.period_ids
            qs_filters["place__project_place_set__availability_set__max__gt"] = 0

        contacts: dict[int, Contact] = {}
        for contact in (
            Contact.objects.filter(user_id__in=[user.id for user in users], **qs_filters)
            .filter(role)
            .select_related("place")
            .order_by("id")
        ):
            contacts.setdefault(contact.user_id, contact)

        contexts = []
        for user in users:
            contact = contacts.get(user.id)
            if contact is None:
                # Audience scope should match, but never send a contact with no
                # surviving qualifying contact row and thus no place.
                continue
            contexts.append(RecipientContext(user=user, place=contact.place))
        return contexts

    @staticmethod
    def _get_custom_student_internship_contexts(
        project: Project, filters: EmailPlanFilters, users: list[User]
    ) -> list[RecipientContext]:
        """Get the context of the named students that have an internship.

        A named student is chosen on purpose, so the activity filter of the group
        path does not apply. The missing-self-evaluation filter does apply and
        narrows the named recipients down, and the internship in the selected
        periods narrows the named students down to those with one.

        :param project: The project the plan belongs to.
        :param filters: The validated EmailPlanFilters instance.
        :param users: The named recipients.
        :returns: One RecipientContext per named student with an internship.
        """
        queryset = Internship.objects.filter(
            student__user_id__in=[user.id for user in users],
            student__project=project,
            project=project,
            status=Internship.DEFINITIVE,
        ).select_related("student", "student__user", "project_place__place")

        if filters.period_ids:
            queryset = queryset.filter(period_id__in=filters.period_ids)
        if filters.discipline_ids:
            queryset = queryset.filter(discipline_id__in=filters.discipline_ids)

        internship_per_user = EmailRecipientService._get_internship_per_user(queryset)

        users_with_approved_self_evaluation: set[int] = set()
        if filters.missing_self_evaluation is True:
            users_with_approved_self_evaluation = set(
                Evaluation.objects.filter(
                    is_self_evaluation=True,
                    is_approved=True,
                    internship__student__user_id__in=[user.id for user in users],
                ).values_list("internship__student__user_id", flat=True)
            )

        contexts = []
        for user in users:
            internship = internship_per_user.get(user.id)
            if internship is None:
                # This target type needs an internship to render, so a named
                # student without one in the selected periods is no recipient.
                continue
            if user.id in users_with_approved_self_evaluation:
                # The plan narrows on students still waiting for a self-evaluation,
                # so one that already has an approved self-evaluation is no recipient.
                continue
            contexts.append(RecipientContext(user=user, student=user, internship=internship))
        return contexts

    @staticmethod
    def _get_custom_contact_internship_contexts(
        project: Project, filters: EmailPlanFilters, users: list[User]
    ) -> list[RecipientContext]:
        """Get the context of the named contacts that are linked to an internship.

        :param project: The project the plan belongs to.
        :param filters: The validated EmailPlanFilters instance.
        :param users: The named recipients.
        :returns: One RecipientContext per named contact with an internship.
        """
        user_ids = [user.id for user in users]
        types = filters.contact_types or ["mentor", "admin"]

        mentors: dict[int, Internship] = {}
        if "mentor" in types:
            mentorships = Mentor.objects.filter(
                user_id__in=user_ids,
                internship__project=project,
                internship__status=Internship.DEFINITIVE,
            ).select_related("internship", "internship__student", "internship__project_place__place")
            if filters.period_ids:
                mentorships = mentorships.filter(internship__period_id__in=filters.period_ids)
            for mentorship in mentorships.order_by("-internship__start_date"):
                mentors.setdefault(mentorship.user_id, mentorship.internship)

        admins: dict[int, Internship] = {}
        if "admin" in types:
            admin_contacts = list(
                Contact.objects.filter(
                    user_id__in=user_ids,
                    is_admin=True,
                    place__project_place_set__project=project,
                ).select_related("place")
            )
            internships = Internship.objects.filter(
                project=project,
                status=Internship.DEFINITIVE,
                project_place__place_id__in=[contact.place_id for contact in admin_contacts],
            ).select_related("student", "project_place__place")
            if filters.period_ids:
                internships = internships.filter(period_id__in=filters.period_ids)

            internship_per_place: dict[int, Internship] = {}
            for internship in internships.order_by("-start_date"):
                internship_per_place.setdefault(internship.project_place.place_id, internship)

            for contact in admin_contacts:
                internship = internship_per_place.get(contact.place_id)
                if internship is not None:
                    admins.setdefault(contact.user_id, internship)

        contexts = []
        for user in users:
            # A contact that is both a mentor and an admin is treated as an admin here;
            # unlike the group path, this named-recipient path yields one email per user.
            admin_internship = admins.get(user.id)
            internship = admin_internship or mentors.get(user.id)
            if internship is None:
                # This target type needs an internship to render, so a named
                # contact without one in the selected periods is no recipient.
                continue
            place = None
            if admin_internship and admin_internship.project_place:
                place = admin_internship.project_place.place
            contexts.append(RecipientContext(user=user, student=internship.student, internship=internship, place=place))
        return contexts

    @staticmethod
    def _get_internship_per_user(queryset: models.QuerySet) -> dict[int, Internship]:
        """Get the most recent internship of every student in the queryset.

        :param queryset: The internships to pick from.
        :returns: The internship per user id of its student.
        """
        internship_per_user: dict[int, Internship] = {}
        for internship in queryset.order_by("-start_date"):
            internship_per_user.setdefault(internship.student.user_id, internship)
        return internship_per_user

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
    def _get_supervisors_context(project: Project, filters: EmailPlanFilters) -> list[RecipientContext]:
        """Get context for project supervisors."""

        users = EmailRecipientService._get_supervisors(project, filters)
        return [RecipientContext(user=user) for user in users]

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

        # The plan editor sends false by default, so only an explicit True may narrow.
        if filters.missing_self_evaluation is True:
            # One EXISTS, so both flags must match the same evaluation. A NOT IN would drop every
            # recipient if an approved self-evaluation sits on an internship with no student.
            approved_self_evaluations = Evaluation.objects.filter(
                internship__student__user=models.OuterRef("pk"), is_self_evaluation=True, is_approved=True
            )
            queryset = queryset.exclude(models.Exists(approved_self_evaluations))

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

        # One filter() call so role and availability bind to the same contact row.
        queryset = User.objects.filter(query, **qs_filters)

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

        # One filter() call so role and project bind to the same contact row.
        queryset = User.objects.filter(query, **qs_filters)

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
