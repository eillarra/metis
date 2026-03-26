from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from metis.services.form_builder.converters import response_to_markdown

from ..base import BaseModel


class FormResponse(BaseModel):
    """A form response linked to a Questioning."""

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name="custom_form_responses")
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    questioning = models.ForeignKey("metis.Questioning", on_delete=models.PROTECT, related_name="responses")
    data = models.JSONField(default=dict)

    class Meta:  # noqa: D106
        db_table = "metis_rel_form_response"
        unique_together = ("content_type", "object_id", "questioning")

    def save(self, *args, **kwargs):
        """Set the created_by field if it is not set."""
        if not self.created_by:
            self.created_by = self.updated_by
        return super().save(*args, **kwargs)

    def clean(self) -> None:
        self.data = self.questioning.clean_response_data(self.data)
        return super().clean()

    @property
    def data_md(self) -> str:
        return response_to_markdown(self)


class FormResponsesMixin(models.Model):
    """A mixin to add form responses to a model."""

    form_responses = GenericRelation(FormResponse)

    class Meta:  # noqa: D106
        abstract = True

    def delete(self, using=None, keep_parents=False):
        # TODO: pre_delete makes more sense, but it has to be set for each model
        if self.form_responses.exists():
            raise models.ProtectedError("Cannot delete object with form responses.", self.form_responses.all())
        return super().delete(using, keep_parents)


class InfoSheet(BaseModel):
    """Specific form responses for the place and student info sheets.

    These can be updated at any time, but when a Questioning.PROJECT_PLACE_INFORMATION or
    Questioning.STUDENT_INFORMATION is open, a FormResponse is created/updated whenever the info sheet is updated,
    linking the new data to the respective questioning.

    This allows us to have a snapshot of the data at the time of the questioning,
    while still being able to update it at any time.
    """

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name="info_sheets")
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    version = models.PositiveSmallIntegerField(default=1)
    data = models.JSONField(default=dict)

    class Meta:  # noqa: D106
        db_table = "metis_rel_info_sheet"
        unique_together = ("content_type", "object_id", "version")

    def save(self, *args, **kwargs):
        """Set the created_by field if it is not set."""
        if not self.created_by:
            self.created_by = self.updated_by
        return super().save(*args, **kwargs)


class InfoSheetsMixin(models.Model):
    """A mixin to add info sheets to a model."""

    info_sheets = GenericRelation(InfoSheet)

    class Meta:  # noqa: D106
        abstract = True


@receiver(post_save, sender=InfoSheet)
def post_save_info_sheet(sender, instance, created, **kwargs):
    """Create or update a FormResponse for the InfoSheet if a Questioning is open."""
    if instance.content_type.model not in ["place", "student"]:
        return

    from metis.models import Place, ProjectPlace, Questioning, Student

    if instance.content_type.model == "place":
        place = Place.objects.get(id=instance.object_id)

        questionings = Questioning.objects.filter(
            type=Questioning.PROJECT_PLACE_INFORMATION,
            project__education=place.education,
            start_at__lte=timezone.localtime(),
            end_at__gte=timezone.localtime(),
        )

        for questioning in questionings:
            project_place = ProjectPlace.objects.filter(place=place, project=questioning.project).first()

            if project_place is None:
                continue

            if not questioning.get_target_group().filter(id=project_place.pk).exists():
                continue

            FormResponse.objects.update_or_create(
                content_type=ContentType.objects.get_for_model(project_place),
                object_id=project_place.pk,
                questioning=questioning,
                defaults={"data": instance.data, "updated_by_id": instance.updated_by.id},
            )

    elif instance.content_type.model == "student":
        student = Student.objects.get(id=instance.object_id)

        questionings = Questioning.objects.filter(
            type=Questioning.STUDENT_INFORMATION,
            project__education=student.education,
            start_at__lte=timezone.localtime(),
            end_at__gte=timezone.localtime(),
        )

        for questioning in questionings:
            if not questioning.get_target_group().filter(id=student.pk).exists():
                continue

            FormResponse.objects.update_or_create(
                content_type=ContentType.objects.get_for_model(student),
                object_id=student.pk,
                questioning=questioning,
                defaults={"data": instance.data, "updated_by_id": instance.updated_by.id},
            )
