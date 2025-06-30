from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from .form_builder.custom_forms import CustomForm


type Visibility = list[Literal["student", "place", "office"]]


class Translation(BaseModel):
    """A translation for a field label or description."""

    nl: str
    en: str


class TextEntryType(BaseModel):
    """A type of text entry for a project or place."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    code: str
    title: Translation


class ProjectTextEntryType(TextEntryType):
    """A text entry type for a project."""

    signature_required: bool = True


class PlaceTextEntryType(TextEntryType):
    """A text entry type for a place."""

    editable_by_place: bool = True


class PlacesConfig(BaseModel):
    """Extra configuration for places."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    form: CustomForm | None = Field(
        default=None,
        description="A custom form to add extra fields to places (`infofiche`)",
    )
    set_disciplines_per_block: bool = Field(
        default=False,
        description="Whether the disciplines for a place are set per Block (e.g. Ba3, Ma1, Ma2), or for the Project",
    )
    text_types: list[PlaceTextEntryType] = Field(
        default=[],
        description="The types of text entries that can be added to a place",
    )


class StudentsConfig(BaseModel):
    """Extra configuration for students."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    form: CustomForm | None = Field(
        default=None,
        description="A custom form to add extra fields to students",
    )


class TimesheetsConfig(BaseModel):
    """Extra configuration for timesheets."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    code: str = "timesheets_extra"
    form: CustomForm | None = Field(
        default=None,
        description="A custom form to add extra fields to timesheets",
    )
    template: str | None = Field(
        default=None,
        description="A custom template to use to download extra form data (if any)",
    )
    title: Translation = Field(
        default=Translation(nl="Extra velden", en="Extra fields"),
        description="The title to use for extra fields in the timesheets form and generated document (if any)",
    )
    visible: Visibility = Field(
        default=["office"],
        description="The roles that can see the extra downloadable document: student, place, office",
    )
    discipline_id: int | None = Field(
        default=None,
        description="The discipline ID to use for the timesheets form (if None, it will be used for all disciplines)",
    )


class EducationConfig(BaseModel):
    """General configuration for an education."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    allow_different_blocks_per_user_in_project: bool = Field(
        default=True,
        description="Whether a user can be in different Blocks for the same Project",
    )
    automatic_internship_approval: bool = Field(
        default=True,
        description="Whether internships are automatically approved when they are created",
    )
    automatic_mentor_assignment: bool = Field(
        default=False,
        description="Whether mentors are automatically assigned to internships when they are created (all from place)",
    )
    email_remind_before: list[int] = Field(
        default=[0, 3, 7],
        description="The number of days before a deadline to send email reminders",
    )
    project_text_types: list[ProjectTextEntryType]
    send_welcome_email: bool = Field(
        default=True,
        description="Whether a welcome email is sent to new contacts created by the education office",
    )
    require_introductory_interview: bool = Field(
        default=False,
        description="Whether an introductory interview is required before an internship can be approved by the place",
    )
    student_update_dates: bool = Field(
        default=False,
        description="Whether students can update their internship dates",
    )

    places: PlacesConfig = Field(
        default_factory=PlacesConfig,
        description="Extra configuration for places",
    )
    students: StudentsConfig = Field(
        default_factory=StudentsConfig,
        description="Extra configuration for students",
    )
    timesheets: list[TimesheetsConfig] = Field(
        default_factory=list,
        description="Extra configuration for timesheets",
    )

    has_certificate: bool = Field(
        default=False,
        description="Whether the education has a certificate that can be generated for students",
    )

    place_contact_is_staff: bool = Field(  # TODO: this should be replaced by another solution
        default=False,
        description="Whether staff level contacts are allowed, or just a simple contact > mentor > admin hierarchy",
    )

    @field_validator("project_text_types")
    def validate_project_text_types(cls, v):
        """Validate project_text_types checking for required entry codes."""
        required = {"project.internship_agreement", "project.privacy_agreement"}
        codes = {c.code for c in v}
        for code in required:
            if code not in codes:
                raise ValueError(f"`project_text_types` must contain and entry with code `{code}`")
        return v


class ProjectConfig(BaseModel):
    """Extra configuration for projects. This overrides the education configuration."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    timesheets: list[TimesheetsConfig] = Field(
        default_factory=list,
        description="Extra configuration for timesheets form",
    )


class PeriodConfig(BaseModel):
    """Configuration for a project period."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    certificate_items: list[TextEntryType] = Field(
        default_factory=list,
        description="Extra entries for the yearly dossier, which will require times",
    )


def validate_education_configuration(config: dict) -> None:
    """Validate an education configuration.

    :param config: The configuration to validate.
    :raises ValueError: If the configuration is invalid.
    """
    try:
        EducationConfig(**config)
    except (TypeError, ValidationError) as exc:
        raise ValueError(exc) from exc


def validate_project_configuration(config: dict) -> None:
    """Validate a project configuration.

    :param config: The configuration to validate.
    :raises ValueError: If the configuration is invalid.
    """
    try:
        ProjectConfig(**config)
    except (TypeError, ValidationError) as exc:
        raise ValueError(exc) from exc


def validate_period_configuration(config: dict) -> None:
    """Validate a period configuration.

    :param config: The configuration to validate.
    :raises ValueError: If the configuration is invalid.
    """
    try:
        PeriodConfig(**config)
    except (TypeError, ValidationError) as exc:
        raise ValueError(exc) from exc
