"""Email address validation helpers."""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email


def validate_email_address(email: str) -> str:
    """Validate and normalize an email address.

    Strips whitespace and lowercases. Malformed addresses (e.g. a stray ``>``) are
    rejected so they can never reach a user record or the email send queue.

    :param email: The address to validate.
    :returns: The validated, lowercased address.
    :raises ValueError: If the email is invalid.
    """
    if not isinstance(email, str):
        raise ValueError(f"Invalid email address: {email!r}")

    email = email.strip().lower()
    try:
        validate_email(email)
    except DjangoValidationError as e:
        raise ValueError(f"Invalid email address: {email!r}") from e

    return email
