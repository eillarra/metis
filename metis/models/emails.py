from datetime import timedelta
from typing import TYPE_CHECKING, Literal, Optional

from django.core.exceptions import ValidationError
from django.db import connection, models
from django.utils import timezone
from pydantic import BaseModel as PydanticBaseModel

from .base import BaseModel, TagsMixin
from .rel import RemarksMixin, append_remarks_tags


if TYPE_CHECKING:
    from .stages.internships import Internship
    from .users import User


def get_email_template_tags(obj: "EmailTemplate", *, type: str = "all") -> list[str]:
    """For an internship, process the tags.

    :param obj: An instance of the Place class.
    :param type: The type of tags to process.
    :returns: A list of tags.
    """
    tags = obj.tags

    # remarks
    if type in {"all", "remarks"}:
        tags = append_remarks_tags(obj, tags=tags)

    return list(set(tags))


class EmailTemplate(RemarksMixin, TagsMixin, BaseModel):
    """Email template model.

    Email templates are used to send emails to students, contacts, mentors, etc.
    Templates can be different by education; if no education is specified, the template is shared by all educations.
    """

    HELPDESK = "helpdesk.metis@ugent.be"

    education = models.ForeignKey(
        "metis.Education", related_name="email_templates", on_delete=models.PROTECT, null=True, blank=True
    )
    code = models.CharField(max_length=64)
    description = models.CharField(max_length=255, default="")
    subject = models.TextField()
    body = models.TextField()
    add_office_in_bcc = models.BooleanField(default=False)
    language = models.CharField(max_length=2, default="nl")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:  # noqa: D106
        db_table = "metis_email_template"
        ordering = ["education", "position", "code"]
        unique_together = ("education", "code", "language")

    def __str__(self) -> str:
        return f"{self.education} - {self.code}"

    @classmethod
    def update_tags(cls, email_template: "EmailTemplate", *, type: str = "all") -> None:
        """Update tags for a place, without calling clean() on the model."""
        tags = get_email_template_tags(email_template, type=type)
        cls.objects.filter(id=email_template.id).update(tags=tags)  # type: ignore

    def can_be_managed_by(self, user) -> bool:
        """Check if user can manage this email template."""
        return self.education.can_be_managed_by(user) if self.education else False

    @property
    def bcc(self) -> list[str]:
        """Get bcc email address."""
        return (
            [self.education.office_email]
            if self.add_office_in_bcc and self.education and self.education.office_email
            else []
        )

    @property
    def reply_to(self) -> list[str]:
        """Get reply-to email address."""
        return [self.education.office_email] if self.education and self.education.office_email else [self.HELPDESK]


class EmailPlanFilters(PydanticBaseModel):
    """Pydantic model for email plan recipient filters."""

    target_type: Literal[
        "students",
        "students_with_internship",
        "contacts",
        "contacts_with_availability",
        "contacts_with_internship",
        "supervisors",
    ]

    # Filters within the project scope
    block_ids: list[int] | None = None
    period_ids: list[int] | None = None
    discipline_ids: list[int] | None = None

    # Contact specific filters
    contact_types: list[Literal["mentor", "admin"]] | None = None

    # Status-based filters
    missing_self_evaluation: bool | None = None
    pending_hour_approval: bool | None = None
    internship_tags: list[str] | None = None

    # Direct recipient override (for direct messages)
    custom_recipient_ids: list[int] | None = None

    @property
    def has_valid_filters(self) -> bool:
        """Check if at least one filter is applied correctly based on type."""
        # Students: Must have Block selection
        if self.target_type == "students":
            if self.block_ids is not None and len(self.block_ids) == 0:
                raise ValueError("At least one block must be selected.")

        # Students with Internship: Must have Internship Period selection
        elif self.target_type == "students_with_internship":
            if self.period_ids is not None and len(self.period_ids) == 0:
                raise ValueError("At least one period must be selected.")

        # Contacts: General selection, no mandatory sub-filters
        elif self.target_type == "contacts":
            pass

        # Contacts with Availability OR Contacts with Internship: Must have Period selection
        elif (
            self.target_type in ("contacts_with_availability", "contacts_with_internship")
            and self.period_ids is not None
            and len(self.period_ids) == 0
        ):
            raise ValueError("At least one period must be selected.")

        return True


class EmailPlan(BaseModel):
    """Email plan for scheduled group/individual communications.

    EmailPlans define the intent to send emails to a group of recipients or specific individuals.
    They get processed into individual EmailLog entries when sent.
    """

    project = models.ForeignKey("metis.Project", related_name="email_plans", on_delete=models.CASCADE)
    subject = models.CharField(max_length=255)
    content = models.TextField()

    # Recipient configuration stored as JSON
    recipient_filters = models.JSONField()  # Stores EmailPlanFilters dict

    # Scheduling
    send_at = models.DateTimeField()

    # Status and type flags
    is_draft = models.BooleanField(default=True)
    is_direct = models.BooleanField(default=False)  # Hide from planned emails list

    # Tracking
    created_by = models.ForeignKey("metis.User", related_name="email_plans", on_delete=models.CASCADE)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:  # noqa: D106
        db_table = "metis_email_plan"
        ordering = ["-send_at", "-created_at"]

    def __str__(self) -> str:
        draft_indicator = " (draft)" if self.is_draft else ""
        direct_indicator = " (direct)" if self.is_direct else ""
        return f"{self.subject}{draft_indicator}{direct_indicator} - {self.send_at}"

    def clean(self) -> None:
        """Validate the EmailPlan instance."""
        super().clean()

        # Automatically adjust send_at if it's too soon (less than 5 minutes from now)
        if not self.processed_at and self.send_at and self.send_at <= timezone.now() + timedelta(minutes=5):
            self.send_at = timezone.now() + timedelta(minutes=5)

        # Validate recipient filters using Pydantic
        if self.recipient_filters is not None:
            try:
                filters = EmailPlanFilters(**self.recipient_filters)
                # Run custom validation logic
                _ = filters.has_valid_filters
            except Exception as e:
                raise ValidationError(f"Invalid recipient filters: {e}") from e

    def save(self, *args, **kwargs):
        """Save the EmailPlan instance."""
        self.clean()
        super().save(*args, **kwargs)

    def can_be_managed_by(self, user) -> bool:
        """Check if user can manage this email plan."""
        return self.project.education.can_be_managed_by(user)

    def get_recipient_filters(self) -> EmailPlanFilters:
        """Get validated recipient filters."""
        if self.recipient_filters is None:
            # Return default filters if none are set
            return EmailPlanFilters(target_type="students")
        return EmailPlanFilters(**self.recipient_filters)

    def get_recipients(self) -> list["User"]:
        """Get the actual recipients based on filters."""
        from ..services.email_recipients import EmailRecipientService

        filters = self.get_recipient_filters()
        return EmailRecipientService.get_recipients(self.project, filters)


class EmailLog(TagsMixin, models.Model):
    """Log of sent emails."""

    project = models.ForeignKey(
        "metis.Project", related_name="email_logs", on_delete=models.SET_NULL, null=True, blank=True
    )
    from_email = models.CharField(max_length=255)
    to = models.JSONField(default=list)
    cc = models.JSONField(default=list)
    bcc = models.JSONField(default=list)
    reply_to = models.JSONField(default=list)
    subject = models.TextField()
    body = models.TextField()
    sent_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:  # noqa: D106
        db_table = "metis_log_email"

    def __str__(self) -> str:
        return f"{self.from_email} to {','.join(self.to)} - ({self.sent_at})"

    @property
    def internship(self) -> Optional["Internship"]:
        """Get internship related to the email. Only if tags contain 'internship.id:{id}'."""
        if self.project and any(tag.startswith("internship.id:") for tag in self.tags):
            internship_id = next((tag.split(":")[1] for tag in self.tags if tag.startswith("internship.id:")), None)
            if internship_id:
                try:
                    return self.project.internships.get(id=internship_id)
                except self.project.internships.model.DoesNotExist:
                    return None
        return None

    @property
    def is_resent(self) -> bool:
        """Check if this email is a resend (has a `_resend.id:` tag)."""
        return any(tag.startswith("_resend.id:") for tag in self.tags)

    def get_original_email_id(self) -> int | None:
        """Get the original email id from the `_resend.id:` tag, if present.

        :returns: The original email id, or None if this is not a resend.
        """
        resend_tag = next((tag for tag in self.tags if tag.startswith("_resend.id:")), None)
        if resend_tag:
            try:
                return int(resend_tag.split(":")[1])
            except (ValueError, IndexError):
                return None
        return None

    def has_queued_resend(self) -> bool:
        """Check if a queued (unsent) resend of this email already exists.

        Uses the efficient ``tags__contains`` JSONField lookup on backends that
        support it (e.g. MySQL in production), and falls back to a Python-side
        tag check on backends without JSON containment support (e.g. SQLite in
        tests).

        :returns: True if an EmailLog with sent_at=None and a `_resend.id:{self.id}` tag exists.
        """
        resend_tag = f"_resend.id:{self.id}"
        queued = EmailLog.objects.filter(sent_at=None)

        if connection.vendor != "sqlite":
            return queued.filter(tags__contains=[resend_tag]).exists()

        return any(resend_tag in (email.tags or []) for email in queued.only("tags"))

    def resend(self) -> "EmailLog":
        """Create a duplicate EmailLog scheduled for sending again.

        The new log keeps the same fields as this one but clears sent_at
        and adds a `_resend.id:{original_id}` tag for traceability.
        The original `_type:` tag is preserved so the email type stays visible.

        :returns: The newly created EmailLog.
        :raises ValueError: If this email has not been sent yet.
        :raises ValueError: If a queued resend of this email already exists.
        """
        if self.sent_at is None:
            raise ValueError("Cannot resend an email that has not been sent yet.")

        if self.has_queued_resend():
            raise ValueError("A queued resend of this email already exists.")

        tags = list(self.tags)
        resend_tag = f"_resend.id:{self.id}"
        if resend_tag not in tags:
            tags.append(resend_tag)

        return EmailLog.objects.create(
            project=self.project,
            from_email=self.from_email,
            to=list(self.to),
            cc=list(self.cc),
            bcc=list(self.bcc),
            reply_to=list(self.reply_to),
            subject=self.subject,
            body=self.body,
            sent_at=None,
            tags=tags,
        )
