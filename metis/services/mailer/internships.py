from typing import TYPE_CHECKING

from .base import format_address, get_template, schedule_template_email


if TYPE_CHECKING:
    from metis.models.places import Place
    from metis.models.stages.internships import Internship
    from metis.models.users import User


def _get_recipient(internship: Internship, to: str) -> User | None:
    """Get the recipient user for the email.

    :param internship: The internship to communicate about.
    :param to: "student" or "place", the recipient of the email.
    :returns: The recipient user, or None when a place recipient is requested but the place has no admin.
    :raises ValueError: If the recipient is invalid.
    """
    if to not in ["student", "place"]:
        raise ValueError(f"Invalid target_group: {to}")

    if to == "student":
        return internship.student.user  # type: ignore

    admin = internship.place.admins.first() if internship.place else None
    return admin.user if admin else None


def get_place_recipient_emails(internship: Internship) -> list[str]:
    """Get the email addresses of the admin contacts of the internship's place.

    :param internship: The internship to communicate about.
    :returns: The list of admin user email addresses. Empty when the place has no admin.
    """
    if not internship.place:
        return []

    return [admin.user.email for admin in internship.place.admins.all()]


def _get_place_admin_users(internship: Internship) -> list[User]:
    """Get all admin users for the internship's place.

    :param internship: The internship to communicate about.
    :returns: List of admin users for the place. Empty when the place has no admin contacts or no place.
    """
    if not internship.place:
        return []

    return [admin.user for admin in internship.place.admins.all()]


def _get_internship_mentor_users_excluding(internship: Internship, exclude_emails: set[str]) -> list[User]:
    """Get mentor users for the internship, excluding any whose email is in ``exclude_emails``.

    :param internship: The internship to communicate about.
    :param exclude_emails: Bare email addresses already receiving the email via another field (e.g. as ``to``).
    :returns: Mentor users not in ``exclude_emails``. Empty when the internship has no mentors.
    """
    return [mentor.user for mentor in internship.mentors.all() if mentor.user.email not in exclude_emails]


def _get_email_tags(template_code: str, internship_id: int, user_id: int, place: Place | None = None) -> list[str]:
    """Get the tags for the email.

    :param template_code: The code of the email template.
    :param internship_id: The ID of the internship.
    :param user_id: The ID of the user contacted (student, mentor, admin).
    :param place: The place of the internship.
    """
    tags = [
        f"_type:{template_code}",
        f"internship.id:{internship_id}",
        f"user.id:{user_id}",
    ]

    if place:
        tags.append(f"place.id:{place.pk}")

    return tags


def _internship_context(internship: Internship, user) -> dict:
    """Build the send context for an internship email.

    Includes the top-level keys declared available by the internship EmailContextSchema
    (project, student, place, period) so templates can use ``{{ project.full_name }}``,
    ``{{ student.name }}``, etc. directly — matching the preview context.

    :param internship: The internship the email is about.
    :param user: The recipient user.
    :returns: The context dict.
    """
    return {
        "internship": internship,
        "user": user,
        "student": internship.student,
        "project": internship.project,
        "place": internship.place,
        "period": internship.period,
        "education": internship.education,
    }


def _get_template_language(internship: Internship, to: str) -> str:
    """Get the language for an internship email template.

    Student-directed emails always use ``nl``: education offices maintain their
    student templates in Dutch, so the place's default language must not decide
    the language of an email sent to the student. Only place-directed emails
    follow the place's default language.

    :param internship: The internship to communicate about.
    :param to: "student" or "place", the recipient of the email.
    :returns: The language code for the template lookup.
    :raises ValueError: If the recipient is invalid.
    """
    if to == "student":
        return "nl"

    if to == "place":
        return internship.place.default_language if internship.place else "nl"

    raise ValueError(f"Invalid target_group: {to}")


def schedule_internship_introductory_interview_email(internship: Internship) -> None:
    """Schedule extra emails to students for an introductory interview.

    :param internship: The internship to communicate about.
    :raises ValueError: If the recipient is invalid.
    """
    education = internship.education
    template_code = "internship.introductory_interview"
    template = get_template(education, template_code, language=_get_template_language(internship, "student"))

    user = _get_recipient(internship, "student")
    tags = _get_email_tags(template_code, internship.pk, user.pk)
    context = _internship_context(internship, user)

    schedule_template_email(
        template=template,
        to=[user.email],
        context=context,
        log_user=user,
        log_project=internship.project,
        tags=tags,
    )


def schedule_internship_approve_email(internship: Internship) -> None:
    """Schedule an email for a definitive internship.

    This is sent when the education office marks an internship as definitive.
    By default the `internship.approve` email is sent to the place.
    If the EducationConfig includes the `require_introductory_interview` flag,
    the student also receives the `internship.introductory_interview` email.

    :param internship: The internship to communicate about.
    """
    education = internship.education
    place_language = _get_template_language(internship, "place")

    template_code = "internship.approve"
    template = get_template(education, template_code, language=place_language)

    users = _get_place_admin_users(internship)
    if not users:
        raise ValueError("No place admin contact found for this internship's place.")

    if education.configuration["require_introductory_interview"]:
        schedule_internship_introductory_interview_email(internship)

    admin_emails = {user.email for user in users}
    mentors = _get_internship_mentor_users_excluding(internship, exclude_emails=admin_emails)

    tags = _get_email_tags(template_code, internship.pk, users[0].pk, internship.place)
    for user in users[1:]:
        tag = f"user.id:{user.pk}"
        if tag not in tags:
            tags.append(tag)
    for mentor in mentors:
        tag = f"user.id:{mentor.pk}"
        if tag not in tags:
            tags.append(tag)
    context = _internship_context(internship, users[0])

    schedule_template_email(
        template=template,
        to=[format_address(user) for user in users],
        cc=[format_address(mentor) for mentor in mentors],
        context=context,
        log_project=internship.project,
        tags=tags,
    )


def schedule_internship_definitive_email(internship: Internship) -> None:
    """Schedule an email for a definitive internship.

    This is only sent to a place when an internship is marked as definitive
    and EducationConfig includes the `automatic_internship_approval` flag.

    :param internship: The internship to communicate about.
    """
    education = internship.education
    template_code = "internship.definitive"
    template = get_template(education, template_code, language=_get_template_language(internship, "place"))

    if not education.configuration["automatic_internship_approval"]:
        return

    users = _get_place_admin_users(internship)
    if not users:
        raise ValueError("No place admin contact found for this internship's place.")

    admin_emails = {user.email for user in users}
    mentors = _get_internship_mentor_users_excluding(internship, exclude_emails=admin_emails)

    tags = _get_email_tags(template_code, internship.pk, users[0].pk, internship.place)
    for user in users[1:]:
        tag = f"user.id:{user.pk}"
        if tag not in tags:
            tags.append(tag)
    for mentor in mentors:
        tag = f"user.id:{mentor.pk}"
        if tag not in tags:
            tags.append(tag)
    context = _internship_context(internship, users[0])

    schedule_template_email(
        template=template,
        to=[format_address(user) for user in users],
        cc=[format_address(mentor) for mentor in mentors],
        context=context,
        log_project=internship.project,
        tags=tags,
    )


def schedule_internship_definitive_student_email(internship: Internship) -> None:
    """Schedule an email for a definitive internship to the student.

    This is only sent to a student when an internship is marked as definitive
    and EducationConfig includes the `student_sees_non_approved_internships` flag.

    :param internship: The internship to communicate about.
    """
    education = internship.education
    template_code = "internship.definitive.student"
    template = get_template(education, template_code, language=_get_template_language(internship, "student"))

    if not education.configuration.get("student_sees_non_approved_internships", False):
        return

    user = _get_recipient(internship, "student")
    tags = _get_email_tags(template_code, internship.pk, user.pk)
    context = _internship_context(internship, user)

    schedule_template_email(
        template=template,
        to=[user.email],
        context=context,
        log_user=user,
        log_project=internship.project,
        tags=tags,
    )


def schedule_internship_approved_email(internship: Internship, to: str = "student") -> None:
    """Schedule an email for an approved internship.

    This is sent when a place approves an internship.

    :param internship: The internship to communicate about.
    :param to: "student" or "place", the recipient of the email.
    :raises ValueError: If the recipient is invalid.
    """
    if to not in ["student", "place"]:
        raise ValueError(f"Invalid recipient: {to}")

    education = internship.education
    template_code = "internship.approved" if to == "student" else "internship.approved.to_place"
    template = get_template(education, template_code, language=_get_template_language(internship, to))

    user = _get_recipient(internship, to)
    tags = _get_email_tags(template_code, internship.pk, user.pk, internship.place if to == "place" else None)
    context = _internship_context(internship, user)

    schedule_template_email(
        template=template,
        to=[user.email],
        context=context,
        log_user=user,
        log_project=internship.project,
        tags=tags,
    )
