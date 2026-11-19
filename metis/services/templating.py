from typing import TYPE_CHECKING, Any

from django.contrib.sites.models import Site
from django.template import Context, Template

from metis.services.email_context import EmailContextSchema, assert_required_keys, log_unavailable_keys


if TYPE_CHECKING:
    from metis.models import Education, Internship, Project, Questioning, Student


def render_context(body: str, context: dict, schema: EmailContextSchema | None = None) -> str:
    """Render a body with a context.

    When a ``schema`` is provided, required context keys are asserted before
    rendering (raising ``MissingContextKeyError`` if any are missing) and
    unavailable top-level tags are logged at debug level (warn-only).

    :param body: The body to render.
    :param context: The context to render the body with.
    :param schema: Optional EmailContextSchema for send-time validation.
    :returns: The rendered body.
    :raises MissingContextKeyError: If a required key is missing from ``context``.
    """
    if schema is not None:
        assert_required_keys(schema, context)
        log_unavailable_keys(schema, body)

    if "base_url" not in context:
        domain = Site.objects.get_current().domain
        context["base_url"] = f"https://{domain}"

    templ = Template(body)
    return templ.render(Context(context))


def get_preview_context(
    education: Education | None = None,
    project: Project | None = None,
    questioning: Questioning | None = None,
    user: Any | None = None,
    student_id: int | None = None,
    internship_id: int | None = None,
    project_place_id: int | None = None,
    evaluation_id: int | None = None,
    project_id: int | None = None,
) -> dict[str, Any]:
    """Get a preview context for a given object.

    :param education: The education to get the context for.
    :param project: The project to get the context for.
    :param questioning: The questioning to get the context for.
    :param user: The user to use as fallback context.
    :param student_id: Explicit student ID.
    :param internship_id: Explicit internship ID.
    :param project_place_id: Explicit project place ID.
    :param evaluation_id: Explicit evaluation ID.
    :param project_id: Explicit project ID (e.g. the active project in the UI).
    :returns: A dictionary with the context.
    """
    from metis.models import Project
    from metis.models.stages.evaluations import Evaluation
    from metis.models.stages.internships import Internship
    from metis.models.stages.project_places import ProjectPlace
    from metis.models.stages.students import Student

    context: dict[str, Any] = {}

    # 1. Determine overrides
    student = None
    internship = None
    project_place = None
    evaluation = None

    if student_id:
        student = Student.objects.filter(pk=student_id).first()

    if internship_id:
        internship = (
            Internship.objects.filter(pk=internship_id).select_related("student", "project_place", "period").first()
        )

    if project_place_id:
        project_place = ProjectPlace.objects.filter(pk=project_place_id).select_related("place").first()

    if evaluation_id:
        evaluation = Evaluation.objects.filter(pk=evaluation_id).select_related("internship").first()

    # Resolve an explicit project_id before the fallback project lookup below.
    if not project and project_id:
        project = Project.objects.filter(pk=project_id).first()

    # Consolidate overrides
    if evaluation and not internship:
        internship = evaluation.internship

    if internship:
        if not student:
            student = internship.student
        if not project_place:
            project_place = internship.project_place

    # 2. Determine Project
    if not project:
        if questioning:
            project = questioning.project
        elif internship:
            project = internship.period.project
        elif student:
            project = student.project
        elif project_place:
            project = project_place.project

    if questioning:
        context["questioning"] = questioning

    if not project and education:
        # Pick the most recent project that has students
        project = Project.objects.filter(education=education, students__isnull=False).order_by("-id").first()
        if not project:
            # Fallback to any project
            project = Project.objects.filter(education=education).order_by("-id").first()

    if not project and not education:
        # Fallback: pick any project (e.g. for shared email templates)
        project = Project.objects.order_by("-id").first()

    if not project:
        return context

    context["project"] = project
    context["education"] = project.education

    # 3. Determine Internship / Student / Place based on questioning target group or general fallback

    # Helper to find internship
    def find_internship(project: Project, student: Student | None = None) -> Internship | None:
        qs = Internship.objects.filter(period__project=project)
        if student:
            qs = qs.filter(student=student)
        return qs.select_related("student", "project_place", "period").order_by("-id").first()

    # 3a. Try to find student/internship from user (if provided)
    # Start looking for "Me" only if I am not a superuser (Education Office usually wants random samples)
    if (
        not student
        and not project_place
        and not internship
        and user
        and user.is_authenticated
        and not user.is_superuser
    ):
        student = Student.objects.filter(project=project, user=user).first()

        if not student:
            # Try to find if user is a contact for a place in this project
            # We look for ProjectPlace where place__contacts__user == user
            project_place = (
                ProjectPlace.objects.filter(project=project, place__contacts__user=user).select_related("place").first()
            )

    # 3b. If we have a student but no internship, try to find one for them
    if student and not internship:
        internship = find_internship(project, student=student)

    if questioning and not (student or project_place or internship):
        if questioning.target_group == "students":
            student = Student.objects.filter(project=project).first()
        elif questioning.target_group == "project_places":
            project_place = ProjectPlace.objects.filter(project=project).first()
        elif "with_internship" in questioning.target_group:
            internship = find_internship(project)

    if not student and not project_place and not internship:
        # Fallback for general templates or when specific lookup failed
        internship = find_internship(project)

        if not internship:
            # If no internship found, try to find independent objects
            student = Student.objects.filter(project=project).first()
            project_place = ProjectPlace.objects.filter(project=project).select_related("place").first()

    # Populate context from what we found
    if internship:
        context["internship"] = internship
        context["period"] = internship.period
        student = internship.student
        project_place = internship.project_place

        # Add evaluation context if available
        if not evaluation:
            evaluation = Evaluation.objects.filter(internship=internship).first()
        if evaluation:
            context["evaluation"] = evaluation

        # Add evaluation_period context
        if internship.evaluation_periods:
            context["evaluation_period"] = internship.evaluation_periods[0]

    if student:
        context["student"] = student
        context["user"] = student.user

    if project_place:
        context["project_place"] = project_place
        context["place"] = project_place.place

        # Add contact/user for place context
        contact = project_place.place.contacts.filter(is_admin=True).first()
        if not contact:
            contact = project_place.place.contacts.first()

        if contact:
            context["contact"] = contact
            if "user" not in context:
                context["user"] = contact.user

    # Helper: Form URL (mock)
    if questioning:
        # In reality, this depends on the token which depends on the target (student/place)
        context["form_url"] = "https://metis.ugent.be/form/preview-token"

    if "user" not in context and user:
        context["user"] = user

    return context


def is_preview_context_in_scope(
    context: dict[str, Any],
    project: Project | None = None,
    education: Education | None = None,
    student_user: Any | None = None,
) -> bool:
    """Check that every object resolved into a preview context belongs to the given scope.

    ``get_preview_context`` loads the explicit ``*_id`` overrides by primary key without any
    scoping, so views rendering user-supplied IDs must validate the result with this.

    :param context: The context returned by ``get_preview_context``.
    :param project: The project all resolved objects must belong to.
    :param education: The education all resolved objects must belong to.
    :param student_user: If given, the context must only describe this user's own student data.
    :returns: Whether the context stays within the given scope.
    """
    ctx_project = context.get("project")
    student = context.get("student")
    internship = context.get("internship")
    project_place = context.get("project_place")
    evaluation = context.get("evaluation")

    if ctx_project is not None and project is not None and ctx_project.pk != project.pk:
        return False
    if ctx_project is not None and education is not None and ctx_project.education_id != education.pk:
        return False

    # With an internship, student and project place are always taken from it.
    ctx_project_id = ctx_project.pk if ctx_project is not None else None
    scoped_objects = (internship,) if internship is not None else (student, project_place)
    if any(obj is not None and obj.project_id != ctx_project_id for obj in scoped_objects):
        return False

    if evaluation is not None and (internship is None or evaluation.internship_id != internship.pk):
        return False

    if student_user is not None:
        if student is None or student.user_id != student_user.pk:
            return False
        # Only the project place of the student's own internship may be exposed.
        if project_place is not None and internship is None:
            return False

    return True
