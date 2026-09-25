import datetime
import logging
import os
from smtplib import SMTPRecipientsRefused
from time import sleep

from django.core.mail import EmailMultiAlternatives
from django.db.models import QuerySet
from django.utils.timezone import now
from huey import crontab
from huey.contrib.djhuey import db_periodic_task
from markdown import markdown

from metis.models.emails import EmailLog
from metis.models.stages.questionings import Questioning
from metis.services.email_context import MissingContextKeyError, resolve_plan_schema, resolve_questioning_schema
from metis.services.graph import reregister_inactive_users
from metis.services.mailer import render_context, schedule_email
from metis.utils.dates import remind_deadline


EMAILS_PER_MINUTE = int(os.getenv("UGENT_EMAILS_PER_MINUTE", 2))
logger = logging.getLogger(__name__)


def extract_and_reregister_users(emails: QuerySet[EmailLog]) -> None:
    """Extract user IDs from email logs and re-register inactive users.

    :param emails: List of email logs to extract user IDs from.
    """
    user_ids = set()
    for email in emails:
        for tag in email.tags:
            if tag.startswith("user.id:"):
                try:
                    user_id = int(tag.split(":")[1])
                    user_ids.add(user_id)
                except (ValueError, IndexError):
                    continue

    if user_ids:
        reregister_inactive_users(list(user_ids))


@db_periodic_task(crontab(minute="*"))
def send_email() -> None:
    """Send the emails that are scheduled.

    TODO: if we get access to mass mailing, use EMAILS_PER_MINUTE to adjust the amount of emails sent
    TODO: see what should be done here and what in the service
    """
    emails = EmailLog.objects.filter(sent_at=None).order_by("created_at")[:EMAILS_PER_MINUTE]
    extract_and_reregister_users(emails)

    for email in emails:
        try:
            html_content = markdown(email.body)
            msg = EmailMultiAlternatives(
                email.subject,
                email.body,
                from_email=email.from_email,
                to=email.to,
                cc=email.cc,
                bcc=email.bcc,
                reply_to=email.reply_to,
            )
            msg.attach_alternative(html_content, "text/html")
            msg.send()
            email.sent_at = now()
            email.save()
        except SMTPRecipientsRefused as e:
            # set sent at as epoch 0 to prevent retrying
            email.sent_at = datetime.datetime.fromtimestamp(0, datetime.UTC)
            email.save()
            logger.error(
                f"Email recipient refused: {e}",
                exc_info=True,
                extra={"email_id": email.pk, "to": email.to, "subject": email.subject},
            )
            raise e
        except ValueError as e:
            # Permanent failure (e.g. malformed recipient address). Retrying will never
            # succeed, so mark the log as failed to unblock the queue.
            email.sent_at = datetime.datetime.fromtimestamp(0, datetime.UTC)
            email.save()
            logger.error(
                f"Email permanently failed: {e}",
                exc_info=True,
                extra={"email_id": email.pk, "to": email.to, "subject": email.subject},
            )
            raise e
        except Exception as e:
            logger.error(
                f"Error while sending email: {e}",
                exc_info=True,
                extra={"email_id": email.pk, "to": email.to, "subject": email.subject},
            )
            raise e

        sleep(60 / EMAILS_PER_MINUTE)


@db_periodic_task(crontab(hour="8", minute="0"))
def schedule_active_questioning_emails(*, force_send: bool = False):
    """Schedule the emails for the active questionings.

    This is an automated task that runs every day at 8:00.

    :param force_send: Whether to send the emails even if we are not in the remind window.
    """
    active_questionings = Questioning.objects.filter_active()  # type: ignore

    for questioning in active_questionings:
        if not questioning.has_email or questioning.disable_automatic_emails:
            continue

        if not force_send and not remind_deadline(now(), questioning.end_at):
            continue

        schedule_questioning_email(questioning)


def schedule_questioning_email(questioning: Questioning, *, filtered_ids: list | None = None):
    """Schedule the emails for the given questioning.

    :param questioning: The questioning for which to schedule the emails.
    :param filtered_ids: A list of IDs to filter the target group.
    """
    if not questioning.has_email:
        return

    if questioning.target_is_project_places():
        schedule_project_place_information_email(questioning, filtered_ids)
    elif questioning.target_is_students():
        schedule_student_questioning_email(questioning, filtered_ids)
    else:
        raise Exception(f"Unsupported target group `{questioning.target_group}` for questioning emails.")


def schedule_project_place_information_email(questioning: Questioning, filtered_ids: list | None = None) -> None:
    """TODO: move from task to a service, as it is reused by the API."""
    target_group = questioning.get_target_group()

    if filtered_ids:
        target_group = target_group.filter(id__in=filtered_ids)

    for project_place in target_group:
        if project_place.form_responses.filter(questioning=questioning).exists():
            continue

        place = project_place.place
        admins = place.contacts.filter(is_admin=True)

        context = {
            "project": questioning.project,
            "questioning": questioning,
            "place": place,
            "confirm_uptodate_url": questioning.get_confirm_uptodate_url(place),
        }

        if admins:
            schema = resolve_questioning_schema(questioning.target_group)
            for admin in admins:
                try:
                    subject = render_context(questioning.email_subject, context, schema=schema)
                    text_content = render_context(questioning.email_body, context, schema=schema)
                except MissingContextKeyError as exc:
                    logger.error(
                        "Skipping questioning email for place %s admin %s: %s",
                        place.id,
                        admin.user.id,
                        exc,
                        extra={"questioning_id": questioning.id, "user_id": admin.user.id},
                    )
                    continue
                schedule_email(
                    from_email=f"{place.education.short_name} UGent <metis@ugent.be>",
                    to=[admin.user.email],
                    reply_to=[questioning.project.education.office_email],
                    subject=subject,
                    text_content=text_content,
                    log_user=admin.user,
                    log_project=questioning.project,
                    tags=[
                        "_type:questioning.reminder",
                        f"questioning.id:{questioning.id}",
                        f"user.id:{admin.user.id}",
                        f"place.id:{place.id}",
                    ],
                )


def schedule_student_questioning_email(questioning: Questioning, filtered_ids: list | None = None) -> None:
    """TODO: move from task to a service, as it is reused by the API.
    And there are things that can be cleaned up, now that we have target groups as model method...
    And fix typing...
    """
    target_group = questioning.get_target_group()

    if filtered_ids:
        target_group = target_group.filter(id__in=filtered_ids)

    for student in target_group:
        if student.form_responses.filter(questioning=questioning).exists():
            continue

        context = {
            "project": questioning.project,
            "questioning": questioning,
            "student": student,
        }

        schema = resolve_questioning_schema(questioning.target_group)
        try:
            subject = render_context(questioning.email_subject, context, schema=schema)
            text_content = render_context(questioning.email_body, context, schema=schema)
        except MissingContextKeyError as exc:
            logger.error(
                "Skipping questioning email for student %s: %s",
                student.id,
                exc,
                extra={"questioning_id": questioning.id, "user_id": student.user.id},
            )
            continue
        schedule_email(
            from_email=f"{questioning.project.education.short_name} UGent <metis@ugent.be>",
            to=[student.user.email],
            reply_to=[questioning.project.education.office_email],
            subject=subject,
            text_content=text_content,
            log_user=student.user,
            log_project=questioning.project,
            tags=["_type:questioning.reminder", f"questioning.id:{questioning.id}", f"user.id:{student.user.id}"],
        )


@db_periodic_task(crontab(minute="*"))
def schedule_planned_emails() -> None:
    """Schedule the emails for the planned emails."""
    from metis.models.emails import EmailPlan
    from metis.services.email_recipients import EmailRecipientService

    plans = EmailPlan.objects.filter(
        is_draft=False,
        processed_at__isnull=True,
        send_at__lte=now(),
    )

    for plan in plans:
        try:
            # We mark it as processed first to avoid double sending if the task fails or takes too long
            # (although it runs in a transaction so it should be fine, but still)
            # Actually, let's keep it simple: process then mark.
            # If we want to be safe against double execution we would need row locking or immediate update.
            # But here we process sequentially.

            # Get recipients with full context (user, student, internship, place)
            contexts = EmailRecipientService.get_recipients_with_context(plan.project, plan.get_recipient_filters())
            plan_schema = resolve_plan_schema(plan.get_recipient_filters().target_type)

            # If no recipients, just mark as processed
            if not contexts:
                plan.processed_at = now()
                plan.save()
                continue

            for context in contexts:
                recipient = context["user"]

                # Add extra context variables.
                # ``base_url`` is auto-injected by ``render_context`` from the
                # current Site, so plans use {{ base_url }} (not site_url).
                msg_context = {
                    "project": plan.project,
                    **context,
                }

                # Render content
                try:
                    subject = render_context(plan.subject, msg_context, schema=plan_schema)
                    body = render_context(plan.content, msg_context, schema=plan_schema)
                except MissingContextKeyError as e:
                    logger.error(
                        f"Skipping planned email for plan {plan.id} recipient {recipient.id}: {e}",
                        extra={"email_plan_id": plan.id, "user_id": recipient.id},
                    )
                    continue
                except Exception as e:
                    logger.error(f"Error rendering email for plan {plan.id} recipient {recipient.id}: {e}")
                    continue

                tags = [
                    "_type:email_plan",
                    f"email_plan.id:{plan.id}",
                    f"user.id:{recipient.id}",
                ]

                if context.get("internship"):
                    tags.append(f"internship.id:{context['internship'].id}")

                schedule_email(
                    from_email=plan.project.from_email,
                    to=[recipient.email],
                    reply_to=plan.project.get_reply_to(suppress_if_from=True),
                    subject=subject,
                    text_content=body,
                    log_user=recipient,
                    log_project=plan.project,
                    tags=tags,
                )

            plan.processed_at = now()
            plan.save()

        except Exception as e:
            logger.error(
                f"Error processing email plan {plan.id}: {e}",
                exc_info=True,
                extra={"email_plan_id": plan.id},
            )
