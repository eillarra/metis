from typing import TYPE_CHECKING

from django.core.exceptions import ValidationError
from django.db import models

from ..base import BaseModel
from ..rel.forms import FormResponsesMixin
from ..rel.remarks import RemarksMixin
from ..rel.texts import TextEntriesMixin


if TYPE_CHECKING:
    from ..educations import Education


class ProjectPlace(FormResponsesMixin, RemarksMixin, TextEntriesMixin, BaseModel):
    """The stagebureau works with a subset of all the places available for each Project."""

    project = models.ForeignKey("metis.Project", related_name="place_set", on_delete=models.CASCADE)
    place = models.ForeignKey("metis.Place", related_name="project_place_set", on_delete=models.PROTECT)
    disciplines = models.ManyToManyField("metis.Discipline", related_name="places")

    is_active = models.BooleanField(default=True)

    class Meta:  # noqa: D106
        db_table = "metis_project_places"
        unique_together = ["project", "place"]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        """Validate the data.

        Things to check:
        - the selected place is one of the available places for the Education
        - the selected disciplines are limited to the disciplines of the Education
        """
        if self.place not in self.education.places.all():
            raise ValidationError("Place is not available for this education.")
        if self.place.is_umbrella:
            raise ValidationError("Umbrella places cannot be offered to a project.")
        # The disciplines check only applies to a stored row: the many-to-many
        # relation does not exist on a transient instance, and the new values
        # are validated by the offering API.
        if self.pk and self.disciplines.filter(education__id__ne=self.education.id).exists():
            raise ValidationError("Disciplines are limited to the disciplines of the education.")
        return super().clean()

    def delete(self, using=None, keep_parents=False):
        """Check if the ProjectPlace can be deleted."""
        for questioning in self.project.questionings.filter(type="student_tops"):
            protected_responses = questioning.responses.filter(data__tops__contains=self.pk)
            if protected_responses.exists():
                raise models.ProtectedError(
                    "Cannot delete object included in `tops` selection. Try hiding it instead.",
                    protected_objects=protected_responses,
                )
        return super().delete(using, keep_parents)

    def can_be_managed_by(self, user) -> bool:
        """Check if the user can manage this ProjectPlace."""
        return self.project.can_be_managed_by(user) or self.place.can_be_managed_by(user)

    @property
    def name(self) -> str:
        """Name of the place."""
        return self.place.name

    @property
    def education(self) -> Education:
        """Education of the ProjectPlace (shortcut)."""
        return self.project.education


class ProjectPlaceAvailability(BaseModel):
    """Assigned availability for a place in a period."""

    project_place = models.ForeignKey("metis.ProjectPlace", related_name="availability_set", on_delete=models.CASCADE)
    period = models.ForeignKey("metis.Period", related_name="availability_set", on_delete=models.CASCADE)
    min = models.PositiveSmallIntegerField(default=0)
    max = models.PositiveSmallIntegerField(default=0)

    class Meta:  # noqa: D106
        db_table = "metis_project_place_availability"
        unique_together = ["project_place", "period"]

    def clean(self) -> None:
        """Validate the data.

        Things to check:
        - the period is one of the available periods for the Project
        - max is greater than min
        """
        if self.period not in self.project_place.project.periods.all():
            raise ValidationError("Period is not available for this project.")
        if self.max < self.min:
            raise ValidationError("Max is smaller than min.")
        return super().clean()
