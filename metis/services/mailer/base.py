import logging
from typing import TYPE_CHECKING, Optional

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
    reply_to: list[str] | None = None,
    log_user: Optional["User"] = None,
    log_project: Optional["Project"] = None,
    tags: list[str] | None = None,
) -> None:
    """Schedule an email to be sent.

    :param from_email: The email address to send the email from.
    :param to: The email addresses to send the email to.
    :param subject: The subject of the email.
    :param text_content: The text content of the email.
    :param bcc: The email addresses to send the email bcc to.
    :param reply_to: The email addresses to set as reply-to.
    :param log_user: The user to log the email for.
    :param log_project: The project to log the email for.
    :param tags: The tags to log the email with.
    """
    from metis.models.emails import EmailLog

    tags = tags or []

    if log_user and f"user.id:{log_user.pk}" not in tags:
        tags.append(f"user.id:{log_user.pk}")

    # Clean shared emails
    to = [clean_shared_email(email) for email in to]

    # Remove duplicate entries
    unique_to = list(set(to))
    unique_bcc = list(set(bcc or []))
    unique_tags = list(set(tags))

    EmailLog.objects.create(
        from_email=from_email,
        to=unique_to,
        bcc=unique_bcc,
        reply_to=reply_to or [],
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
    reply_to: list[str] | None = None,
    context: dict | None = None,
    log_user: Optional["User"] = None,
    log_project: Optional["Project"] = None,
    tags: list[str] | None = None,
) -> None:
    """Schedule an email based on a template.

    :param template: The email template to use.
    :param to: The email addresses to send the email to.
    :param bcc: The email addresses to send the email bcc to.
    :param reply_to: The email addresses to set as reply-to.
    :param context: The context to render the email with.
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
            reply_to=reply_to,
            log_user=log_user,
            log_project=log_project,
            tags=tags,
        )

        translation.activate(active_language)

    except Exception as exc:
        logger.error(f"Error while sending email: {exc}", exc_info=True, extra={"template": template.code})
        raise exc
