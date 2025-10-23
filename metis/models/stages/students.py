from typing import TYPE_CHECKING

from django.contrib.contenttypes.models import ContentType
from django.db import models

from ..base import BaseModel, TagsMixin
from ..rel.forms import FormResponsesMixin, InfoSheetsMixin
from ..rel.remarks import RemarksMixin, append_remarks_tags
from ..rel.texts import TextEntry
from .internships import Internship


if TYPE_CHECKING:
    from ..educations import Education


def get_student_tags(obj: "Student", *, type: str = "all") -> list[str]:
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


class Student(FormResponsesMixin, InfoSheetsMixin, RemarksMixin, TagsMixin, BaseModel):
    """A Student is a User that is linked to a Project."""

    user = models.ForeignKey("metis.User", related_name="student_set", on_delete=models.PROTECT)
    project = models.ForeignKey("metis.Project", related_name="students", on_delete=models.PROTECT)
    block = models.ForeignKey("metis.ProgramBlock", related_name="students", on_delete=models.PROTECT)
    track = models.ForeignKey("metis.Track", related_name="students", null=True, blank=True, on_delete=models.SET_NULL)
    number = models.CharField(max_length=8, default="", blank=True)

    is_active = models.BooleanField(default=True)

    oasis_data = models.JSONField(default=dict, blank=True)

    class Meta:  # noqa: D106
        ordering = ["project", "block__position"]
        unique_together = ("user", "project", "block")

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        """Save student instance, padding the student number with leading zeros."""
        if self.number and self.number.isdigit():
            self.number = self.number.zfill(8)
        return super().save(*args, **kwargs)

    @classmethod
    def update_tags(cls, student: "Student", *, type: str = "all") -> None:
        """Update tags for a student, without calling clean() on the model."""
        tags = get_student_tags(student, type=type)
        cls.objects.filter(id=student.id).update(tags=tags)

    def can_be_managed_by(self, user):
        return self.project.can_be_managed_by(user) or self.user == user

    def has_signed_required_texts(self) -> bool:
        required_text_ids = self.project.required_texts.values_list("id", flat=True)
        text_entry_content_type = ContentType.objects.get_for_model(TextEntry)
        return self.user.signatures.filter(
            content_type=text_entry_content_type, object_id__in=required_text_ids
        ).count() == len(self.project.required_texts)

    def get_internship_history(self, definitive_only: bool = True) -> models.QuerySet["Internship"]:
        """Get all internships of the student in the block.

        The block of the student can be used to track internships across different programs.

        :param definitive_only: If True, only return internships that are definitive.
        """
        internships = Internship.objects.filter(student__user=self.user, student__track=self.track).order_by(
            "start_date"
        )

        if definitive_only:
            internships = internships.filter(status=Internship.DEFINITIVE)

        return internships

    @property
    def email(self) -> str:
        """Email address of the student."""
        return self.user.email

    @property
    def first_name(self) -> str:
        """First name of the student."""
        return self.user.first_name

    @property
    def name(self) -> str:
        """Name of the student."""
        return self.user.name

    @property
    def q(self) -> str:
        """Query string for the student."""
        return "+".join([self.user.first_name, self.user.last_name]).lower()

    @property
    def reverse_name(self) -> str:
        """Name in reverse order, e.g. 'Doe, John'."""
        return self.user.reverse_name

    @property
    def photo_url(self) -> str | None:
        """URL to the student's photo."""
        return self.user.photo_url

    @property
    def education(self) -> "Education":
        """Education of the ProjectPlace (shortcut)."""
        return self.project.education
