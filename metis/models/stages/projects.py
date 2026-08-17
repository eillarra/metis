from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from pydantic import BaseModel as PydanticBaseModel
from pydantic import ConfigDict, RootModel, field_validator, model_validator
from pydantic import ValidationError as PydanticValidationError

from metis.models.rel.files import SecretFileMixin
from metis.services.configurator import (
    PeriodConfig,
    validate_period_configuration,
    validate_project_configuration,
)

from ..base import BaseModel
from ..rel import FilesMixin, TextEntriesMixin


if TYPE_CHECKING:
    from ..places import Place
    from ..rel import TextEntry
    from .project_places import ProjectPlace
    from .students import Student


class PeriodBreak(PydanticBaseModel):
    """A break in an internship period."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    start_date: date
    end_date: date

    @field_validator("start_date", "end_date")
    def validate_date(cls, value: date | str) -> date:
        """If we get a string, convert it to a date."""
        if isinstance(value, str):
            return datetime.strptime(value, "%Y-%m-%d").date()
        return value

    @model_validator(mode="after")
    def check_dates(self) -> "PeriodBreak":  # noqa: D102
        if self.start_date > self.end_date:
            raise ValueError("The start date should be before the end date.")
        return self


class PeriodBreaks(RootModel):
    """A list of breaks in an internship."""

    root: list[PeriodBreak]

    def __iter__(self):
        return iter(self.root)


def validate_breaks(obj: "Period") -> None:
    """Validate the breaks for a Period.

    This function checks whether the breaks are valid for the given period.
    Raises a ValidationError if the breaks are invalid.

    :param obj: An instance of the Internship class.
    :raises ValidationError: If the breaks are invalid
    """
    try:
        breaks = PeriodBreaks.model_validate(obj.breaks)
    except (TypeError, PydanticValidationError) as exc:
        raise ValidationError("Breaks should be a list of objects with start_date and end_date.") from exc

    start_date = (
        obj.start_date if isinstance(obj.start_date, date) else datetime.strptime(obj.start_date, "%Y-%m-%d").date()
    )
    end_date = obj.end_date if isinstance(obj.end_date, date) else datetime.strptime(obj.end_date, "%Y-%m-%d").date()

    for break_ in breaks:
        if break_.start_date < start_date or break_.end_date > end_date:
            raise ValidationError("Breaks should be within the start and end date of the internship.")


class ProjectManager(models.Manager):
    """Custom manager for the Project model."""

    def get_queryset(self, *, prefetch_related: bool = False):
        """Get the queryset for the Project model.

        :param prefetch_related: If True, prefetch related objects to optimize queries.
        :returns: A queryset of active projects.
        """
        if prefetch_related:
            return (
                super()
                .get_queryset()
                .filter(is_active=True)
                .prefetch_related(
                    "updated_by",
                    "periods__program_internship__block",
                    "periods__updated_by",
                    "questionings__updated_by",
                )
            )
        return super().get_queryset().filter(is_active=True)

    def filter_by_place(self, place: "Place", *, prefetch_related: bool = False):
        """Filter projects by a specific place.

        :param place: The place to filter projects by.
        :param prefetch_related: If True, prefetch related objects to optimize queries.
        :returns: A queryset of projects that are associated with the given place.
        """
        return self.get_queryset(prefetch_related=prefetch_related).filter(place_set__place=place)


class Project(FilesMixin, TextEntriesMixin, SecretFileMixin, BaseModel):
    """A project is a collection of internships for an academic year or other period of time.

    Projects are created so that the planner can distribute students to places. It is mainly an administrative tool.
    """

    education = models.ForeignKey("metis.Education", related_name="projects", on_delete=models.PROTECT)
    program = models.ForeignKey("metis.Program", related_name="projects", on_delete=models.PROTECT)
    name = models.CharField(max_length=32)

    is_active = models.BooleanField(default=True)
    config = models.JSONField(default=dict)

    uuid = models.UUIDField(default=uuid4, editable=False, unique=True)

    places = models.ManyToManyField("metis.Place", through="metis.ProjectPlace")

    objects = ProjectManager()

    class Meta:  # noqa: D106
        ordering = ["education", "-name"]
        unique_together = ["education", "program", "name"]

    # TODO: QUESTION: there are dates in the old database, do we need them or do we use the period/project dates?

    # number_of_periods = ???
    # min_place_choices
    # max_place_choices
    # dates: select_period,

    def clean(self) -> None:
        if self.program.education != self.education:
            raise ValidationError("Choose a program from the same education")

        try:
            validate_project_configuration(self.config)
        except ValueError as exc:
            raise ValidationError({"config": [str(exc)]}) from exc

        return super().clean()

    def __str__(self) -> str:
        return f"{self.education} {self.name}"

    def can_be_managed_by(self, user) -> bool:
        return self.education.can_be_managed_by(user)

    @property
    def full_name(self) -> str:
        return f"{self.education.short_name} / {self.name}"

    @property
    def year(self) -> str:
        try:
            return f"{self.start_date.year}-{self.end_date.strftime('%y')}"
        except Exception:
            return self.name

    @property
    def start_date(self) -> date:
        return self.periods.first().start_date

    @property
    def end_date(self) -> date:
        return self.periods.last().end_date

    @property
    def duration(self) -> timedelta:
        return self.end_at - self.start_at

    @property
    def is_open(self) -> bool:
        return (
            self.is_active
            and self.periods.exists()
            and (self.start_date <= timezone.localtime().date() <= self.end_date)
        )

    @property
    def project_places(self) -> models.QuerySet["ProjectPlace"]:
        """ProjectPlaces for this project.

        This is just an alias for the place_set to use similar syntax as for periods.
        """
        return self.place_set.all()  # type: ignore

    @property
    def required_texts(self) -> models.QuerySet["TextEntry"]:
        """Texts required for this project."""
        required_codes = {text_type["code"] for text_type in self.education.configuration["project_text_types"]}
        return self.texts.filter(code__in=required_codes)

    @property
    def from_email(self) -> str:
        """From email address for EmailPlan outgoing emails.

        Uses the education office email when it is a @ugent.be address, so replies
        go directly to the education inbox rather than to metis@ugent.be.
        Falls back to the generic metis@ugent.be sender otherwise.
        """
        office_email = self.education.office_email
        if office_email and office_email.endswith("@ugent.be"):
            return f"{self.education.short_name} UGent <{office_email}>"
        return f"{self.education.short_name} UGent <metis@ugent.be>"

    def get_reply_to(self, *, suppress_if_from: bool = False) -> list[str] | None:
        """Return the reply-to address for outgoing emails.

        :param suppress_if_from: When True, returns None if the office email is already
            used as the From address (i.e. it ends with @ugent.be), avoiding a redundant
            Reply-To header. Use this for EmailPlan sends. For transactional emails leave
            it False so the header is always set.
        :returns: A list with the office email, or None.
        """
        office_email = self.education.office_email
        if not office_email:
            return None
        if suppress_if_from and office_email.endswith("@ugent.be"):
            return None
        return [office_email]

    @property
    def reply_to(self) -> list[str] | None:
        """Reply-to email address for transactional emails."""
        return self.get_reply_to()

    @property
    def configuration(self) -> dict:
        """Validated configuration with defaults and intelligent merging."""
        from metis.services.configurator import EducationConfig, ProjectConfig, merge_pydantic_models

        education_configuration = self.education.configuration

        education_config_model = EducationConfig(**education_configuration)
        project_config_model = ProjectConfig(**(self.config or {}))
        merged_config = merge_pydantic_models(education_config_model, project_config_model)

        return {
            "timesheets": merged_config.get("timesheets", []),
            "places": merged_config.get("places", {}),
            "file_types": merged_config.get("file_types", []),
            "generated_document_types": merged_config.get("generated_document_types", []),
            "sparta_id": merged_config.get("sparta_id"),
        }


class Period(BaseModel):
    """A first proposal is made based on the ProgramInternships defined at ProgramBlock level."""

    project = models.ForeignKey("metis.Project", related_name="periods", on_delete=models.CASCADE)
    program_internship = models.ForeignKey("metis.ProgramInternship", related_name="periods", on_delete=models.PROTECT)
    name = models.CharField(max_length=240)
    start_date = models.DateField()
    end_date = models.DateField()
    breaks = models.JSONField(default=list)
    config = models.JSONField(default=dict)

    class Meta:  # noqa: D106
        db_table = "metis_project_periods"
        ordering = ["project", "start_date"]
        unique_together = ["project", "program_internship"]

    def clean(self) -> None:
        if self.start_date > self.end_date:
            raise ValidationError("Start date must be before end date.")
        if self.program_internship.block.program != self.project.program:
            raise ValidationError("Choose a program internship from the project program")

        try:
            validate_period_configuration(self.config)
        except ValueError as exc:
            raise ValidationError({"config": [str(exc)]}) from exc

        validate_breaks(self)

        return super().clean()

    def __str__(self) -> str:
        return self.full_name

    @property
    def full_name(self) -> str:
        """Full name of the period, including block name."""
        return f"{self.program_internship.block} / {self.name}"

    @property
    def is_open(self) -> bool:
        """Boolean indicating whether the period is currently open."""
        return self.start_date <= timezone.localtime().date() <= self.end_date

    @property
    def configuration(self) -> dict:
        """Validated configuration with defaults."""
        return PeriodConfig(**self.config).model_dump()

    def accepts_cases(self, *, extension_days: int = 4) -> bool:
        """De casus wordt 'automatisch' gekoppeld aan een stage. De uiterste indiendatum kan per project ingesteld
        worden (Dit wordt ingesteld op niveau van het 'Casustype', analoog aan de instellingen van de datums voor
        beoordeling stages), typisch is deze uiterste datum relatief tov einddatum van de stage van de student.
        (De einddatum van de stage van een student valt mogelijks niet samen met een blokgrens.)
        """
        return self.is_open or (self.end_date + timezone.timedelta(days=extension_days) < timezone.localtime().date())

    @property
    def project_places(self) -> models.QuerySet["ProjectPlace"]:
        """ProjectPlaces that have availability for this period."""
        return self.get_project_places(ignore_availability=False)

    @property
    def students(self, *, active: bool = True) -> models.QuerySet["Student"]:
        """Students that are enrolled in this period's Block."""
        return self.project.students.filter(is_active=active, block=self.program_internship.block)  # type: ignore

    def get_project_places(self, *, ignore_availability: bool = False) -> models.QuerySet["ProjectPlace"]:
        """Get ProjectPlaces for this period.

        :param ignore_availability: If True, return all ProjectPlaces, even if they have no availability.
        :returns: ProjectPlaces for this period.
        """
        if ignore_availability:
            return self.project.project_places
        return self.project.project_places.filter(availability_set__period=self, availability_set__min__gt=0)
