"""Service to invite contacts to a place."""

from typing import TYPE_CHECKING

from rest_framework.exceptions import ValidationError as ApiValidationError

from metis.models.places import Contact
from metis.models.stages.projects import Project
from metis.models.users import User
from metis.services.mailer.contacts import schedule_welcome_email
from metis.utils.emails import validate_email_address


if TYPE_CHECKING:
    from metis.models.places import Place


def _get_validated_email(email: str) -> str:
    """Validate an email address.

    :param email: The email address to validate.
    :returns: The validated email address in lowercase.
    :raises ApiValidationError: If the email address is invalid.
    """
    try:
        return validate_email_address(email)
    except ValueError as exc:
        raise ApiValidationError({"email": ["Invalid email address."]}) from exc


def invite_contact(
    place: Place,
    name: str,
    emails: list[str],
    *,
    by: User,
    project_id: int | None = None,
    flags: dict | None = None,
) -> Contact:
    """Invite a contact to a place.

    The account is created when no user has the given addresses. Re-inviting the same
    person does not create a second contact.

    :param place: The place to invite the contact to.
    :param name: The name of the contact.
    :param emails: The email addresses of the contact.
    :param by: The user inviting the contact.
    :param project_id: The id of the project to tag the welcome email with, if any.
    :param flags: The contact flags to set on the new contact. Umbrella places
        always get an admin contact that is no mentor.
    :returns: The contact of the place.
    :raises ApiValidationError: If no email address is given.
    """
    validated_emails = [_get_validated_email(email) for email in emails or []]

    if not validated_emails:
        raise ApiValidationError({"emails": ["Must provide emails"]})

    flags = dict(flags or {})
    if place.is_umbrella:
        # Umbrella places only carry admins, whatever flags the caller sends.
        flags.update(is_admin=True, is_mentor=False)

    user = User.create_from_name_emails(name=name, emails=validated_emails)

    # Re-inviting an existing contact must not blow up on the unique (place, user) constraint.
    contact, created = Contact.objects.get_or_create(
        place=place,
        user=user,
        defaults={"created_by": by, **flags},
    )

    if not created and place.is_umbrella and (not contact.is_admin or contact.is_mentor):
        contact.is_admin = True
        contact.is_mentor = False
        contact.save(update_fields=["is_admin", "is_mentor"])

    if contact.education.configuration["send_welcome_email"]:
        schedule_contact_welcome_email(contact, project_id)

    return contact


def schedule_contact_welcome_email(contact: Contact, project_id: int | None) -> None:
    """Schedule an invitation email for a contact, adding the project info to the email logs (if set).

    :param contact: The contact to send the welcome email to.
    :param project_id: The id of the project to tag the welcome email with, if any.
    """
    project = None

    if project_id:
        try:
            project = Project.objects.get(id=project_id, education=contact.place.education)
        except Project.DoesNotExist:
            project = None

    schedule_welcome_email(contact, project=project)
