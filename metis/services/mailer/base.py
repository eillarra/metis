import logging
from email.utils import formataddr, parseaddr
from typing import TYPE_CHECKING, Optional

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.utils import translation

from metis.services.email_context import MissingContextKeyError, resolve_template_schema
from metis.services.templating import render_context


if TYPE_CHECKING:
    from metis.models import Education, EmailTemplate, Project, User


logger = logging.getLogger(__name__)


def clean_shared_email(fake_email: str) -> str:
    """Clean a shared email.

    Sometimes we are forced to use shared emails, that we internally format as: address++ourpart@fld.com
    These are not real emails, so we need to clean it to get the real email: address@fld.com

    :param fake_email: The fake email to clean.
    :returns: The cleaned email.
    """
    if "++" not in fake_email:
        return fake_email

    return fake_email.split("++")[0] + "@" + fake_email.split("@")[1]


def format_address(user: "User") -> str:
    """Format a user's email as an RFC 5322 address with a display name.

    :param user: The user to format the address for.
    :returns: ``"Name <email>"`` (quoted as needed) when the user has a non-empty name,
        otherwise the bare email.
    """
    name = (user.name or "").strip()
    return formataddr((name, user.email)) if name else user.email


def _bare_address(address: str) -> str:
    """Return the bare email address from a possibly display-name-formatted string.

    :param address: an email address, optionally formatted as ``"Name <email>"``.
    :returns: the bare email address, or the input when it cannot be parsed.
    """
    parsed = parseaddr(address)[1]
    return parsed or address


def sanitize_address(address: str) -> str | None:
    """Normalize and validate a single email address.

    Handles display-name formatting (``"Name <email>"``) and shared-email aliases
    (``address++part@fld.com``). Malformed addresses (e.g. a stray ``>``) are rejected:
    they poison the send loop, since Django's SMTP backend raises ``ValueError`` on them.

    :param address: an email address, optionally formatted as ``"Name <email>"``.
    :returns: the normalized address (display name preserved when present), or None when invalid.
    """
    name, bare = parseaddr(address.strip())
    bare = clean_shared_email(bare or address.strip())
    try:
        validate_email(bare)
    except DjangoValidationError:
        return None
    return formataddr((name, bare)) if name else bare


def sanitize_addresses(addresses: list[str]) -> list[str]:
    """Sanitize a list of email addresses, dropping invalid ones with a warning.

    :param addresses: the addresses to sanitize.
    :returns: the list of valid, normalized addresses.
    """
    sanitized = []
    for address in addresses:
        valid = sanitize_address(address)
        if valid is None:
            logger.warning("Dropping invalid email address: %r", address)
            continue
        sanitized.append(valid)
    return sanitized


def _dedupe_addresses(to: list[str], bcc: list[str], cc: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Deduplicate ``to``, ``bcc`` and ``cc`` on the bare email address.

    ``to`` wins: an address already present in ``to`` is dropped from ``bcc`` and ``cc``.
    Within each list the first occurrence is kept (preserving order) and later duplicates are dropped.

    :param to: primary recipients.
    :param bcc: blind-carbon-copy recipients.
    :param cc: carbon-copy recipients.
    :returns: a tuple of deduplicated ``(to, bcc, cc)`` lists.
    """
    seen: set[str] = set()

    def _keep(addresses: list[str]) -> list[str]:
        kept: list[str] = []
        for address in addresses:
            bare = _bare_address(address)
            if bare in seen:
                continue
            seen.add(bare)
            kept.append(address)
        return kept

    return _keep(to), _keep(bcc), _keep(cc)


def get_template(education: "Education", code: str, language: str = "nl") -> "EmailTemplate":
    """Get an email template for an education.

    :param education: The education to get the email template for.
    :param code: The code of the email template to get.
    :param language: The language of the email template to get.
    :returns: The email template for the education, code and language.
    :raises ValueError: If the email template is not found.
    """
    from metis.models import EmailTemplate

    try:
        return EmailTemplate.objects.get(code=code, education=education, language=language)
    except EmailTemplate.DoesNotExist:
        try:
            return EmailTemplate.objects.get(code=code, education=None, language=language)
        except EmailTemplate.DoesNotExist:
            logger.error(
                f"Email template not found for education={education}, code={code}, language={language}",
                extra={"education": str(education), "code": code, "language": language},
            )

    raise ValueError(f"Email template not found for {education} - {code} - {language}")


def schedule_email(
    *,
    from_email: str = "UGent <metis@ugent.be>",
    to: list[str],
    subject: str,
    text_content: str,
    bcc: list[str] | None = None,
    cc: list[str] | None = None,
    reply_to: list[str] | None = None,
    log_user: Optional["User"] = None,
    log_project: Optional["Project"] = None,
    tags: list[str] | None = None,
) -> None:
    """Schedule an email to be sent.

    :param from_email: The email address to send the email from.
    :param to: The email addresses to send the email to.
    :param subject: The subject of the email.
    :param text_content: text content of the email.
    :param bcc: email addresses to send email bcc to.
    :param cc: email addresses to send email cc to.
    :param reply_to: email addresses to set reply-to.
    :param log_user: The user to log the email for.
    :param log_project: The project to log the email for.
    :param tags: The tags to log the email with.
    """
    from metis.models.emails import EmailLog

    tags = tags or []

    if log_user and f"user.id:{log_user.pk}" not in tags:
        tags.append(f"user.id:{log_user.pk}")

    # Clean shared emails, normalize display-name formatting, and drop invalid
    # addresses (a malformed address crashes the send task and is retried forever).
    to = sanitize_addresses(to)
    cc = sanitize_addresses(cc or [])
    bcc = sanitize_addresses(bcc or [])

    if not to and not cc and not bcc:
        logger.warning("No valid recipients, skipping email: %s", subject, extra={"subject": subject})
        return

    # Remove duplicate entries, comparing on the bare email address so that
    # "Name <a@b.com>" and "a@b.com" collapse, and a recipient in ``to`` is
    # never also sent a copy via ``cc`` or ``bcc``.
    unique_to, unique_bcc, unique_cc = _dedupe_addresses(to, bcc, cc)
    unique_tags = list(set(tags))

    EmailLog.objects.create(
        from_email=from_email,
        to=unique_to,
        bcc=unique_bcc,
        cc=unique_cc,
        reply_to=sanitize_addresses(reply_to) if reply_to else [],
        subject=subject,
        body=text_content,
        project=log_project,
        tags=unique_tags,
    )


def schedule_template_email(
    *,
    template: "EmailTemplate",
    to: list[str],
    bcc: list[str] | None = None,
    cc: list[str] | None = None,
    reply_to: list[str] | None = None,
    context: dict | None = None,
    log_user: Optional["User"] = None,
    log_project: Optional["Project"] = None,
    tags: list[str] | None = None,
) -> None:
    """Schedule an email based on a template.

    :param template: The email template to use.
    :param to: email addresses to send email to.
    :param bcc: email addresses to send email bcc to.
    :param cc: email addresses to send email cc to.
    :param reply_to: email addresses to set reply-to.
    :param context: context to render the email with.
    :param log_user: The user to log the email for.
    :param log_project: The project to log the email for.
    :param tags: The tags to log the email with.
    """
    try:
        active_language = translation.get_language()
        translation.activate(template.language)

        from_email = (
            f"{log_project.education.short_name} UGent <metis@ugent.be>" if log_project else "UGent <metis@ugent.be>"
        )
        reply_to = reply_to or (log_project.reply_to if log_project and log_project.reply_to else template.reply_to)

        schema = resolve_template_schema(template.code)
        ctx = context or {}

        try:
            subject = render_context(template.subject, ctx, schema=schema)
            text_content = render_context(template.body, ctx, schema=schema)
        except MissingContextKeyError as exc:
            logger.error(
                "Skipping email send for template %s: %s",
                template.code,
                exc,
                extra={"template_code": template.code, "log_user_id": log_user.pk if log_user else None},
            )
            translation.activate(active_language)
            return

        schedule_email(
            from_email=from_email,
            to=to,
            subject=subject,
            text_content=text_content,
            bcc=template.bcc + (bcc or []),
            cc=cc,
            reply_to=reply_to,
            log_user=log_user,
            log_project=log_project,
            tags=tags,
        )

        translation.activate(active_language)

    except Exception as exc:
        logger.error(f"Error while sending email: {exc}", exc_info=True, extra={"template": template.code})
        raise exc
