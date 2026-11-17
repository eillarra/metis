"""Email address validation helpers."""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email


# The length of an email field: `validate_email` lets longer addresses through, the database doesn't.
MAX_EMAIL_LENGTH = 254


class InvalidEmailError(ValueError):
    """An email address that cannot be used: it is not a string, not valid, or too long.

    Subclassing ``ValueError`` keeps the existing handlers and callers working.
    """


def validate_email_address(email: str) -> str:
    """Validate and normalize an email address.

    Strips whitespace and lowercases. Malformed addresses (e.g. a stray ``>``) are
    rejected so they can never reach a user record or the email send queue.

    :param email: The address to validate.
    :returns: The validated, lowercased address.
    :raises InvalidEmailError: If the email is invalid.
    """
    if not isinstance(email, str):
        raise InvalidEmailError(f"Invalid email address: {email!r}")

    email = email.strip().lower()
    try:
        validate_email(email)
    except DjangoValidationError as e:
        raise InvalidEmailError(f"Invalid email address: {email!r}") from e

    if len(email) > MAX_EMAIL_LENGTH:
        raise InvalidEmailError(f"Invalid email address: longer than {MAX_EMAIL_LENGTH} characters: {email!r}")

    return email


def split_mailbox(email: str) -> tuple[str, str]:
    """Split an email address into the mailbox it is delivered to: its local part up to a `+`, and its domain.

    `jan+stage@fld.com` is delivered to `jan@fld.com`, and so are the aliases `jan++part@fld.com` that the education
    office makes for people who share a mailbox.

    :param email: A validated email address.
    :returns: The lowercased local part of the mailbox, and the domain.
    :raises InvalidEmailError: If the address has no local part before its `+`.
    """
    local, _, domain = email.lower().rpartition("@")
    mailbox = local.split("+", 1)[0]

    if not mailbox or not domain:
        raise InvalidEmailError(f"Invalid email address: {email!r}")

    return mailbox, domain
