"""Service for bulk importing students from an Excel file.

Parses an `.xlsx` file with a `Students` sheet, validates every row, and either
returns a preview (`dry_run=True`) or creates the students in a single
transaction (`dry_run=False`).
"""

from __future__ import annotations

from io import BytesIO
from typing import TYPE_CHECKING

import polars as pl
from django.core.validators import validate_email
from django.db import transaction

from metis.models import ProgramBlock, Student, Track, User


if TYPE_CHECKING:
    from metis.models import Project


REQUIRED_COLUMNS = ["name", "email", "student_number", "block_name"]
OPTIONAL_COLUMNS = ["track_name"]
ALL_COLUMNS = REQUIRED_COLUMNS + OPTIONAL_COLUMNS


def _read_students_sheet(file_obj) -> pl.DataFrame:
    """Read the `Students` sheet from an uploaded file object.

    :param file_obj: A file-like object (or Django `UploadedFile`) containing the xlsx.
    :returns: A polars DataFrame with the sheet contents.
    :raises ValueError: If the sheet cannot be read.
    """
    try:
        return pl.read_excel(file_obj, sheet_name="Students", engine="openpyxl")
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Could not read 'Students' sheet: {exc}") from exc


def _cell(value) -> str | None:
    """Normalize a polars cell value to a stripped string or None."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _resolve_blocks(education) -> dict[str, list[ProgramBlock]]:
    """Return a mapping of lowercased block name to ProgramBlock list for the education."""
    blocks: dict[str, list[ProgramBlock]] = {}
    for block in ProgramBlock.objects.filter(program__education=education).select_related("program"):
        blocks.setdefault(block.name.lower(), []).append(block)
    return blocks


def _resolve_tracks(education) -> dict[str, list[Track]]:
    """Return a mapping of lowercased track name to Track list for the education."""
    tracks: dict[str, list[Track]] = {}
    for track in Track.objects.filter(program__education=education).select_related("program"):
        tracks.setdefault(track.name.lower(), []).append(track)
    return tracks


def _validate_email(email: str) -> str | None:
    """Return a normalized lowercased email, or None if invalid."""
    try:
        validate_email(email)
    except Exception:  # noqa: BLE001
        return None
    return email.lower()


def _normalize_name(name: str) -> str:
    """Normalize a name to ``First Last`` order.

    UGent data commonly uses the ``Surname, First`` (reverse) format. If a single
    comma is present, the parts are swapped so ``User.create_from_name_emails``
    — which splits on whitespace into ``first_name`` / ``last_name`` — receives
    the name in the expected ``First Last`` order.

    :param name: The raw name cell value (already stripped/non-empty).
    :returns: The name in ``First Last`` order.
    """
    if "," in name:
        parts = [p.strip() for p in name.split(",")]
        if len(parts) == 2 and all(parts):
            return f"{parts[1]} {parts[0]}"
    return name


def validate_rows(df: pl.DataFrame, project: Project) -> tuple[list[dict], list[dict]]:
    """Validate every row of the DataFrame.

    :param df: The parsed DataFrame.
    :param project: The project students will be created in.
    :returns: A tuple of (valid_rows, errors) where each error is `{"row": int, "message": str}`
        (row numbers are 1-based including the header, so the first data row is row 2) and each
        valid_row is a dict with the resolved `block`, `track` and `number` ready for creation.
    """
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    blocks = _resolve_blocks(project.education)
    tracks = _resolve_tracks(project.education)
    all_tracks = list(Track.objects.filter(program__education=project.education))
    track_count = len(all_tracks)

    valid_rows: list[dict] = []
    errors: list[dict] = []

    for index, row in enumerate(df.iter_rows(named=True), start=2):  # row 1 is the header
        name = _cell(row.get("name"))
        email = _cell(row.get("email"))
        block_name = _cell(row.get("block_name"))
        track_name = _cell(row.get("track_name")) if "track_name" in df.columns else None
        number = _cell(row.get("student_number")) if "student_number" in df.columns else None

        if not name:
            errors.append({"row": index, "message": "Name is required"})
            continue
        name = _normalize_name(name)
        if not email:
            errors.append({"row": index, "message": "Email is required"})
            continue
        validated = _validate_email(email)
        if validated is None:
            errors.append({"row": index, "message": f"Invalid email address '{email}'"})
            continue
        email = validated

        if not number:
            errors.append({"row": index, "message": "Student number is required"})
            continue
        if len(number) > 8:
            errors.append({"row": index, "message": "Student number must be at most 8 characters"})
            continue

        if not block_name:
            errors.append({"row": index, "message": "Block name is required"})
            continue
        matched_blocks = blocks.get(block_name.lower(), [])
        if not matched_blocks:
            errors.append({"row": index, "message": f"Unknown block name '{block_name}'"})
            continue
        if len(matched_blocks) > 1:
            names = ", ".join(f"{b.name} ({b.program.name})" for b in matched_blocks)
            errors.append({"row": index, "message": f"Ambiguous block name '{block_name}': {names}"})
            continue
        block = matched_blocks[0]

        track = None
        if track_count == 1:
            # Exactly one track in the education: always assign it.
            track = all_tracks[0]
        elif track_count > 1:
            # Multiple tracks: track_name is required.
            if not track_name:
                errors.append({"row": index, "message": "Track name is required"})
                continue
            matched_tracks = tracks.get(track_name.lower(), [])
            if not matched_tracks:
                errors.append({"row": index, "message": f"Unknown track name '{track_name}'"})
                continue
            if len(matched_tracks) > 1:
                names = ", ".join(f"{t.name} ({t.program.name})" for t in matched_tracks)
                errors.append({"row": index, "message": f"Ambiguous track name '{track_name}': {names}"})
                continue
            track = matched_tracks[0]

        valid_rows.append(
            {
                "name": name,
                "email": email,
                "block": block,
                "track": track,
                "number": number,
            }
        )

    return valid_rows, errors


def bulk_import(file_obj, project: Project, *, dry_run: bool, acting_user: User | None = None) -> dict:
    """Parse, validate and (optionally) create students from an Excel file.

    :param file_obj: A file-like object (or Django `UploadedFile`) with the xlsx contents.
    :param project: The project students will be created in.
    :param dry_run: When True, only validate and return a preview. When False, create students.
    :param acting_user: The office member performing the import. Recorded as
        ``created_by``/``updated_by`` on each new ``Student`` (mirrors the ``invite`` action).
    :returns: A result dict (see module docstring for the contract).
    """
    df = _read_students_sheet(file_obj)
    valid_rows, errors = validate_rows(df, project)

    total_rows = df.height
    valid_count = len(valid_rows)
    error_count = len(errors)

    if dry_run:
        return {
            "dry_run": True,
            "total_rows": total_rows,
            "valid_count": valid_count,
            "error_count": error_count,
            "errors": errors,
            "would_create": valid_count,
            "would_skip": 0,
        }

    created = 0
    skipped = 0
    with transaction.atomic():
        for row in valid_rows:
            user = User.create_from_name_emails(name=row["name"], emails=[row["email"]], register_at_ugent=False)
            student, was_created = Student.objects.get_or_create(
                user=user,
                project=project,
                block=row["block"],
                defaults={
                    "track": row["track"],
                    "number": row["number"],
                    "created_by": acting_user,
                    "updated_by": acting_user,
                },
            )
            if was_created:
                created += 1
            else:
                skipped += 1

    return {"dry_run": False, "created": created, "skipped": skipped, "errors": errors}


def build_template_buffer(project: Project) -> BytesIO:
    """Build an in-memory xlsx template for the project's education.

    The template has a `Students` sheet with the header row (no data) and a `Reference`
    sheet listing the valid block and track names for the education.
    """
    import xlsxwriter

    students_df = pl.DataFrame({col: [] for col in ALL_COLUMNS})

    reference_rows: list[dict] = []
    for program in project.education.programs.all():
        for block in program.blocks.all():
            reference_rows.append({"type": "block", "name": block.name, "program": program.name})
        for track in program.tracks.all():
            reference_rows.append({"type": "track", "name": track.name, "program": program.name})
    reference_df = pl.DataFrame(reference_rows, schema={"type": pl.Utf8, "name": pl.Utf8, "program": pl.Utf8})

    buffer = BytesIO()
    with pl.Config(float_precision=2), xlsxwriter.Workbook(buffer) as workbook:
        students_df.write_excel(workbook=workbook, worksheet="Students")
        reference_df.write_excel(workbook=workbook, worksheet="Reference")
    buffer.seek(0)
    return buffer
