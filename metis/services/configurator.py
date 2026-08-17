from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from .form_builder.custom_forms import CustomForm


type Visibility = list[Literal["student", "place", "office"]]


def merge_pydantic_models(base: BaseModel, override: BaseModel) -> dict[str, Any]:
    """Intelligently merge two Pydantic models, with override taking precedence.

    Only non-None values from the override model will replace base model values.
    This allows for partial overrides without losing other configuration.

    :param base: The base model with default values.
    :param override: The override model with partial values.
    :returns: Merged dictionary with combined values.
    """
    base_dict = base.model_dump()
    override_dict = override.model_dump(exclude_none=True)

    def deep_merge(base_data: dict, override_data: dict) -> dict:
        """Recursively merge dictionaries."""
        result = base_data.copy()

        for key, value in override_data.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = deep_merge(result[key], value)
            else:
                result[key] = value

        return result

    return deep_merge(base_dict, override_dict)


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


class FileTypeConfig(BaseModel):
    """A file type configuration."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    code: str
    title: Translation
    accept: str = Field(default=".pdf", description="Accepted file extensions")
    visibility: Visibility = Field(default=["student"], description="Who can see this file type")
    uploadable: Visibility = Field(default=["office"], description="Who can upload this file type")
    required: bool = Field(default=False, description="Whether this file type is required")
    date_select: bool = Field(default=False, description="Whether to show date selection fields")
    allow_public_access: bool = Field(default=False, description="Whether this file type allows public access via URL")
    extra_tags: list[str] = Field(default_factory=list, description="Additional tags to apply to files of this type")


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
    file_types: list[FileTypeConfig] = Field(
        default=[],
        description="The types of files that can be added to a place",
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


class GeneratedDocumentTypeConfig(BaseModel):
    """Configuration for a generated PDF document type.

    Unlike ``FileTypeConfig`` (uploaded files), generated documents are rendered
    on-the-fly from HTML templates by ``InternshipPdfSecretView``. Each education
    declares which generated PDFs it supports via ``generated_document_types``.

    The ``template`` field is optional: when omitted, the PDF view falls back to
    ``pdfs/internship_{code}.html`` (generic) or the existing timesheets logic.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    code: str
    title: Translation
    template: str | None = Field(
        default=None,
        description="Optional override path for the HTML template (e.g. pdfs/_custom/law/internship_affiche.html)",
    )


class EducationConfig(BaseModel):
    """General configuration for an education."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    allow_different_blocks_per_user_in_project: bool = Field(
        default=True,
        description=(
            "Whether a user can be in different Blocks for the same Project. "
            "When True, the same user can have multiple Student records for one project (one per block). "
            "The Student model has unique_together constraint on (user, project, block)."
        ),
    )
    automatic_internship_approval: bool = Field(
        default=True,
        description="Whether internships are automatically approved when they are created",
    )
    automatic_mentor_assignment: Literal["all", "admin", "none"] = Field(
        default="none",
        description="Whether mentors are automatically assigned to internships when they are created",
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

    student_can_update_dates: bool = Field(
        default=False,
        description="Whether students can update their internship dates",
    )
    student_sees_non_approved_internships: bool = Field(
        default=False,
        description="Whether students can see their definitive internships (even if not approved yet)",
    )

    email_remind_before: list[int] = Field(
        default=[0, 3],
        description="The number of days before a deadline to send email reminders",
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
    generated_document_types: list[GeneratedDocumentTypeConfig] = Field(
        default_factory=list,
        description="Generated PDF documents supported by this education (e.g. affiche, infofiche_student, logboek)",
    )

    place_contact_is_staff: bool = Field(  # TODO: this should be replaced by another solution
        default=False,
        description="Whether staff level contacts are allowed, or just a simple contact > mentor > admin hierarchy",
    )
    allow_preplanning_without_place: bool = Field(
        default=False,
        description=("Whether the education allows creating preplanning internships without a place."),
    )
    allow_sparta_link: bool = Field(
        default=False,
        description="Whether projects for this education can be linked to a Sparta project via config.",
    )
    populate_tops_skip_lists: bool = Field(
        default=True,
        description=(
            "Whether to populate place_ids/discipline_ids/skip_place_ids props "
            "for TOPS/questioning tasks in the student area."
        ),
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


class ProjectPlacesConfig(BaseModel):
    """Partial places configuration for project overrides. All fields are optional."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    form: CustomForm | None = None
    set_disciplines_per_block: bool | None = None
    text_types: list[PlaceTextEntryType] | None = None
    file_types: list[FileTypeConfig] = Field(
        default_factory=lambda: [
            FileTypeConfig(
                code="risicoanalyse",
                title=Translation(nl="Risicoanalyse", en="Risk analysis"),
                visibility=["place", "student"],
                uploadable=["office", "place", "student"],
                extra_tags=["_allow_from:internship"],
            ),
            FileTypeConfig(
                code="raamovereenkomst",
                title=Translation(nl="Raamovereenkomst", en="Framework agreement"),
                visibility=["place"],
                uploadable=["office"],
            ),
        ],
        description="The types of files that can be added to a place",
    )


class ProjectConfig(BaseModel):
    """Extra configuration for projects. This overrides the education configuration."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    sparta_id: int | None = Field(
        default=None,
        description="The Sparta project ID in the legacy Sparta database, if this project syncs from Sparta.",
    )
    timesheets: list[TimesheetsConfig] | None = None
    places: ProjectPlacesConfig = Field(default_factory=ProjectPlacesConfig)
    file_types: list[FileTypeConfig] = Field(
        default_factory=lambda: [
            FileTypeConfig(
                code="stagegids",
                title=Translation(nl="Stagegids", en="Internship guide"),
                visibility=["place", "student"],
                uploadable=["office"],
                allow_public_access=True,
            ),
        ],
        description="The types of files that can be added to a project",
    )

    @field_validator("sparta_id")
    @classmethod
    def validate_sparta_id(cls, v):
        """Reject non-positive Sparta project IDs (they are legacy DB primary keys)."""
        if v is not None and v < 1:
            raise ValueError("sparta_id must be a positive integer (Sparta legacy DB primary key).")
        return v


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
