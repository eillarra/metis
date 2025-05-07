from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from modeltranslation.translator import TranslationOptions

from metis.services.configurator import EducationConfig, validate_education_configuration

from .base import BaseModel
from .rel import RemarksMixin


class Faculty(BaseModel):
    """A faculty at the university."""

    name = models.CharField(max_length=160)

    class Meta:  # noqa: D106
        verbose_name_plural = "faculties"

    def __str__(self) -> str:
        return self.name


class FacultyTranslationOptions(TranslationOptions):
    """Translation options for the faculty model."""

    fields = ("name",)


class Education(BaseModel):
    """An education at the university."""

    faculty = models.ForeignKey("metis.Faculty", related_name="educations", on_delete=models.PROTECT)
    code = models.CharField(max_length=16, unique=True)
    name = models.CharField(max_length=160)
    short_name = models.CharField(max_length=80)
    description = models.TextField(default="", blank=True)
    office_members = models.ManyToManyField("metis.User", related_name="education_set", blank=True)
    office_email = models.EmailField(default="", blank=True)
    config = models.JSONField(default=dict)

    def clean(self) -> None:
        try:
            validate_education_configuration(self.config)
        except ValueError as exc:
            raise ValidationError({"config": [str(exc)]}) from exc
        return super().clean()

    def __str__(self) -> str:
        return self.short_name

    def can_be_managed_by(self, user) -> bool:
        return self.office_members.filter(pk=user.pk).exists()

    def get_office_url(self) -> str:
        return reverse("education_office", args=[self.code])

    @property
    def configuration(self) -> dict:
        """Validated configuration with defaults."""
        return EducationConfig(**self.config).model_dump()


class EducationTranslationOptions(TranslationOptions):
    """Translation options for the education model."""

    fields = ("name", "short_name", "description")
