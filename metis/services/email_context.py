"""Email context schema registry.

Centralizes the mapping between an email "kind" (template code, EmailPlan
target_type, or Questioning target_group) and the context shape it exposes to
templates. This is the single source of truth used by:

- The CheatSheet (which tags to show).
- The render/preview endpoint (validation warnings for unavailable tags).
- (Future) send-time validation of required keys.

All definitions are programmatic (typed by pydantic) and live next to the
pipelines that build the context — no DB field, no drift. Templates whose code
is not in the registry fall back to the ``generic`` schema (the kitchen-sink
context assembled by ``get_preview_context``), so legacy/manual/shared templates
keep working unchanged.
"""

from __future__ import annotations

import logging
import re

from pydantic import BaseModel, ConfigDict


logger = logging.getLogger(__name__)


class MissingContextKeyError(ValueError):
    """Raised at send time when a required context key is missing.

    Caught by the email pipelines so the send is skipped for that recipient
    (the email is not sent rather than sent broken), and logged.
    """


class EmailContextSchema(BaseModel):
    """Declares which context keys an email kind exposes to templates.

    File-type / document-type tags are available when their top-level object is in
    ``available_keys``: ``{{ project.get_shared_url_* }}`` when ``project`` is
    available, ``{{ internship.get_shared_url_* }}`` and
    ``{{ internship.get_shared_document_url_* }}`` when ``internship`` is available.

    :param kind: The kind identifier (template code, target_type, or target_group).
    :param available_keys: Top-level context keys the template may reference.
    :param required_keys: Subset of ``available_keys`` that must be non-null at render time.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: str
    available_keys: list[str]
    required_keys: list[str]


# --- Generic fallback (mirrors get_preview_context kitchen-sink) -----------------

# Canonical entity-hierarchy key order (mirrors the CheatSheet general-tags order):
#   education -> project -> internship -> period -> place -> contact -> student -> user
#   -> evaluation -> evaluation_period -> questioning -> project_place -> form_url -> base_url -> extras
# All available_keys / required_keys lists below follow this order.

GENERIC_KEYS = [
    "education",
    "project",
    "internship",
    "period",
    "place",
    "contact",
    "student",
    "user",
    "evaluation",
    "evaluation_period",
    "questioning",
    "project_place",
    "form_url",
    "base_url",
]

GENERIC_SCHEMA = EmailContextSchema(
    kind="generic",
    available_keys=GENERIC_KEYS,
    required_keys=["user"],
)


# --- EmailTemplate codes (internship pipeline) -----------------------------------

INTERNSHIP_KEYS = ["education", "project", "internship", "period", "place", "student", "user", "base_url"]

EMAIL_TEMPLATE_SCHEMAS: dict[str, EmailContextSchema] = {
    # Internship lifecycle — sent by metis/services/mailer/internships.py
    "internship.introductory_interview": EmailContextSchema(
        kind="internship.introductory_interview",
        available_keys=INTERNSHIP_KEYS,
        required_keys=["internship", "user"],
    ),
    "internship.approve": EmailContextSchema(
        kind="internship.approve",
        available_keys=INTERNSHIP_KEYS,
        required_keys=["internship", "user"],
    ),
    "internship.definitive": EmailContextSchema(
        kind="internship.definitive",
        available_keys=INTERNSHIP_KEYS,
        required_keys=["internship", "user"],
    ),
    "internship.definitive.student": EmailContextSchema(
        kind="internship.definitive.student",
        available_keys=INTERNSHIP_KEYS,
        required_keys=["internship", "user"],
    ),
    "internship.approved": EmailContextSchema(
        kind="internship.approved",
        available_keys=INTERNSHIP_KEYS,
        required_keys=["internship", "user"],
    ),
    "internship.approved.to_place": EmailContextSchema(
        kind="internship.approved.to_place",
        available_keys=INTERNSHIP_KEYS,
        required_keys=["internship", "user"],
    ),
    # Evaluation pipeline — sent by metis/services/mailer/evaluations.py
    "evaluation.reminder": EmailContextSchema(
        kind="evaluation.reminder",
        available_keys=["education", "project", "internship", "place", "student", "evaluation_period", "base_url"],
        required_keys=["internship", "evaluation_period"],
    ),
    "evaluation.approved": EmailContextSchema(
        kind="evaluation.approved",
        available_keys=["education", "project", "internship", "place", "student", "user", "evaluation", "base_url"],
        required_keys=["evaluation"],
    ),
    # Contact pipeline — sent by metis/services/mailer/contacts.py
    "contact.welcome": EmailContextSchema(
        kind="contact.welcome",
        available_keys=["education", "project", "place", "contact", "user", "base_url"],
        required_keys=["contact"],
    ),
    "automate.emails.bouncing": EmailContextSchema(
        kind="automate.emails.bouncing",
        available_keys=["education", "place", "contact", "user", "bouncing_email", "base_url"],
        required_keys=["contact"],
    ),
    # Certificate pipeline — sent by metis/services/mailer/certificates.py
    "certificate.approve": EmailContextSchema(
        kind="certificate.approve",
        available_keys=["education", "project", "internship", "period", "place", "student", "user", "base_url"],
        required_keys=["education", "internship", "student"],
    ),
    "certificate.approved": EmailContextSchema(
        kind="certificate.approved",
        available_keys=["education", "project", "internship", "period", "place", "student", "user", "base_url"],
        required_keys=["education", "internship", "student"],
    ),
}


# --- EmailPlan target_types ------------------------------------------------------
#
# Derived from metis/services/email_recipients.py RecipientContext fields
# combined with the plan send context (site_url, project + RecipientContext).

EMAIL_PLAN_SCHEMAS: dict[str, EmailContextSchema] = {
    "students": EmailContextSchema(
        kind="plan.students",
        available_keys=["project", "student", "user", "base_url"],
        required_keys=["user"],
    ),
    "students_with_internship": EmailContextSchema(
        kind="plan.students_with_internship",
        available_keys=["project", "internship", "period", "place", "student", "user", "base_url"],
        required_keys=["internship", "user"],
    ),
    "contacts": EmailContextSchema(
        kind="plan.contacts",
        available_keys=["project", "place", "user", "base_url"],
        required_keys=["user"],
    ),
    "contacts_with_availability": EmailContextSchema(
        kind="plan.contacts_with_availability",
        available_keys=["project", "place", "user", "base_url"],
        required_keys=["user"],
    ),
    "contacts_with_internship": EmailContextSchema(
        kind="plan.contacts_with_internship",
        available_keys=["project", "internship", "place", "student", "user", "base_url"],
        required_keys=["internship", "user"],
    ),
    "supervisors": EmailContextSchema(
        kind="plan.supervisors",
        available_keys=["project", "user", "base_url"],
        required_keys=["user"],
    ),
}


# --- Questioning target_groups ---------------------------------------------------
#
# Questioning emails use Questioning.email_subject/email_body (not EmailTemplate
# rows), rendered via metis/tasks/emails.py with these context shapes.

QUESTIONING_SCHEMAS: dict[str, EmailContextSchema] = {
    "students": EmailContextSchema(
        kind="questioning.students",
        available_keys=["project", "student", "user", "questioning", "base_url"],
        required_keys=["questioning", "student"],
    ),
    "students_with_internship": EmailContextSchema(
        kind="questioning.students_with_internship",
        available_keys=["project", "internship", "student", "user", "questioning", "base_url"],
        required_keys=["questioning", "student"],
    ),
    "project_places": EmailContextSchema(
        kind="questioning.project_places",
        available_keys=["project", "place", "contact", "user", "questioning", "confirm_uptodate_url", "base_url"],
        required_keys=["questioning", "place"],
    ),
    "project_places_with_internship": EmailContextSchema(
        kind="questioning.project_places_with_internship",
        available_keys=[
            "project",
            "internship",
            "place",
            "contact",
            "user",
            "questioning",
            "confirm_uptodate_url",
            "base_url",
        ],
        required_keys=["questioning", "place"],
    ),
}


# --- Send-time required-keys assertion -----------------------------------------


def assert_required_keys(schema: EmailContextSchema, context: dict) -> None:
    """Assert that all ``required_keys`` are present and non-null in ``context``.

    :param schema: The resolved EmailContextSchema for the email being sent.
    :param context: The render context dict.
    :raises MissingContextKeyError: If any required key is missing or None.
    """
    missing = [k for k in schema.required_keys if not context.get(k)]
    if missing:
        raise MissingContextKeyError(f"Missing required context keys for {schema.kind}: {', '.join(missing)}")


def log_unavailable_keys(schema: EmailContextSchema, body: str) -> None:
    """Log a debug warning for top-level tags whose key is not in ``available_keys``.

    Warn-only: never raises. The ``[code]`` placeholder resilience already handles
    missing file/document types at render time.

    :param schema: The resolved EmailContextSchema.
    :param body: The template text.
    """
    available = set(schema.available_keys)
    for key in parse_template_tags(body):
        if key not in available:
            logger.debug(
                "Template tag '{{ %s.… }}' is not in available_keys for %s",
                key,
                schema.kind,
            )


# --- Resolution helpers --------------------------------------------------------


def resolve_template_schema(template_code: str | None) -> EmailContextSchema:
    """Resolve the context schema for an EmailTemplate code.

    Falls back to ``generic`` when the code is unknown/None (legacy, manual, or
    shared templates), preserving the current kitchen-sink behavior.

    :param template_code: The EmailTemplate.code value.
    :returns: The resolved EmailContextSchema.
    """
    if not template_code:
        return GENERIC_SCHEMA
    return EMAIL_TEMPLATE_SCHEMAS.get(template_code, GENERIC_SCHEMA)


def resolve_plan_schema(target_type: str | None) -> EmailContextSchema:
    """Resolve the context schema for an EmailPlan target_type.

    :param target_type: The EmailPlanFilters.target_type value.
    :returns: The resolved EmailContextSchema, or ``generic`` if unknown.
    """
    if not target_type:
        return GENERIC_SCHEMA
    return EMAIL_PLAN_SCHEMAS.get(target_type, GENERIC_SCHEMA)


def resolve_questioning_schema(target_group: str | None) -> EmailContextSchema:
    """Resolve the context schema for a Questioning target_group.

    :param target_group: The Questioning.target_group value.
    :returns: The resolved EmailContextSchema, or ``generic`` if unknown.
    """
    if not target_group:
        return GENERIC_SCHEMA
    return QUESTIONING_SCHEMAS.get(target_group, GENERIC_SCHEMA)


# --- Template tag parsing & validation ------------------------------------------

# Matches Django template variable tags: {{ key.attr... }} or {{ key.method_* }}
_TAG_RE = re.compile(r"{{\s*([a-zA-Z_][a-zA-Z0-9_]*)([\w.]*)\s*}}")


def parse_template_tags(body: str) -> list[str]:
    """Extract the top-level context keys referenced by a template body.

    :param body: The template text (subject and/or body).
    :returns: Sorted list of unique top-level keys found in ``{{ key.… }}`` tags.
    """
    return sorted({m.group(1) for m in _TAG_RE.finditer(body)})


def parse_file_type_codes(body: str, prefix: str) -> list[str]:
    """Extract the ``CODE`` values from ``{{ obj.<prefix>_CODE }}`` tags.

    :param body: The template text.
    :param prefix: The method prefix to match, e.g. ``get_shared_url_`` or
        ``get_shared_document_url_``.
    :returns: Sorted list of unique codes found.
    """
    pattern = re.compile(r"{{\s*[a-zA-Z_][a-zA-Z0-9_]*\." + re.escape(prefix) + r"([a-zA-Z0-9_]+)\s*}}")
    return sorted({m.group(1) for m in pattern.finditer(body)})


def parse_typed_file_type_codes(body: str, obj: str, prefix: str) -> list[str]:
    """Extract ``CODE`` values from ``{{ obj.<prefix>_CODE }}`` tags for a specific object.

    :param body: The template text.
    :param obj: The object prefix to match (e.g. ``project`` or ``internship``).
    :param prefix: The method prefix to match (e.g. ``get_shared_url_``).
    :returns: Sorted list of unique codes found.
    """
    pattern = re.compile(r"{{\s*" + re.escape(obj) + r"\." + re.escape(prefix) + r"([a-zA-Z0-9_]+)\s*}}")
    return sorted({m.group(1) for m in pattern.finditer(body)})


def validate_template(
    body: str,
    schema: EmailContextSchema,
    *,
    project_file_type_codes: list[str] | None = None,
    places_file_type_codes: list[str] | None = None,
    document_type_codes: list[str] | None = None,
) -> list[str]:
    """Validate a template body against a context schema and project file/document types.

    Returns human-readable warnings (empty list when everything is valid). This is
    warn-only: it never raises, so editing/sending is never blocked. Missing
    file/document types already render a ``[code]`` placeholder at send time.

    File-type tags are validated by their object prefix:
    - ``{{ project.get_shared_url_CODE }}`` → ``project_file_type_codes`` (when source allows project).
    - ``{{ internship.get_shared_url_CODE }}`` → ``places_file_type_codes`` (when source allows internship).
    - ``{{ internship.get_shared_document_url_CODE }}`` → ``document_type_codes`` (when source allows internship).

    :param body: The template text (subject and/or body concatenated).
    :param schema: The resolved EmailContextSchema for this template's kind.
    :param project_file_type_codes: Codes available via ``{{ project.get_shared_url_* }}``.
    :param places_file_type_codes: Codes available via ``{{ internship.get_shared_url_* }}``.
    :param document_type_codes: Codes available via ``{{ internship.get_shared_document_url_* }}``.
    :returns: A list of warning strings.
    """
    warnings: list[str] = []
    available = set(schema.available_keys)

    # 1. Top-level keys not in the schema.
    for key in parse_template_tags(body):
        if key not in available:
            warnings.append(f"'{{{{{key}…}}}}' is not available for this template kind ({schema.kind}).")

    # 2. File-type / document-type codes, gated by available_keys membership.
    if "project" in available:
        for code in parse_typed_file_type_codes(body, "project", "get_shared_url_"):
            if project_file_type_codes is not None and code not in project_file_type_codes:
                warnings.append(f"File type '{code}' is not available for the selected project.")
    if "internship" in available:
        for code in parse_typed_file_type_codes(body, "internship", "get_shared_url_"):
            if places_file_type_codes is not None and code not in places_file_type_codes:
                warnings.append(f"File type '{code}' is not available for the selected project.")
        for code in parse_typed_file_type_codes(body, "internship", "get_shared_document_url_"):
            if document_type_codes is not None and code not in document_type_codes:
                warnings.append(f"Document type '{code}' is not available for the selected project.")

    return warnings
