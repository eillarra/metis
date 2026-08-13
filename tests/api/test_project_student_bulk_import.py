"""Tests for the ProjectViewSet bulk student import endpoints."""

from datetime import date
from http import HTTPStatus as status
from io import BytesIO

import polars as pl
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from metis.models import Program, ProgramBlock, Student, User


XLSX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _xlsx_file(rows: list[dict], sheet: str = "Students") -> SimpleUploadedFile:
    """Build an in-memory xlsx file from a list of row dicts."""
    buffer = BytesIO()
    pl.DataFrame(rows).write_excel(buffer, worksheet=sheet)
    buffer.seek(0)
    return SimpleUploadedFile("students.xlsx", buffer.getvalue(), content_type=XLSX_CONTENT_TYPE)


@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    def test_bulk_import_forbidden(self, api_client, t_project):  # noqa: D102
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"dry_run": "true"})
        assert response.status_code == status.FORBIDDEN

    def test_bulk_import_template_forbidden(self, api_client, t_project):  # noqa: D102
        url = reverse("v1:project-bulk-import-template", args=[t_project.education_id, t_project.id])
        response = api_client.get(url)
        assert response.status_code == status.FORBIDDEN


@pytest.mark.api
class TestForOfficeMember:
    """Tests for an office member in t_education."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_office_member)

    def test_bulk_import_dry_run_valid(self, t_project, api_client):  # noqa: D102
        rows = [
            {
                "name": "Alice Doe",
                "email": "alice@example.com",
                "block_name": "Ba3",
                "track_name": "Track A",
                "student_number": "20240001",
            },
            {
                "name": "Bob Smith",
                "email": "bob@example.com",
                "block_name": "Ma1",
                "track_name": "Track A",
                "student_number": "20240002",
            },
            {
                "name": "Carol Jones",
                "email": "carol@example.com",
                "block_name": "Ma2",
                "track_name": "Track A",
                "student_number": "20240003",
            },
        ]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(
            url,
            {"file": _xlsx_file(rows), "dry_run": "true"},
            format="multipart",
        )

        assert response.status_code == status.OK, response.content
        data = response.json()
        assert data["dry_run"] is True
        assert data["total_rows"] == 3
        assert data["valid_count"] == 3
        assert data["error_count"] == 0
        assert data["would_create"] == 3
        assert data["errors"] == []

    def test_bulk_import_dry_run_unknown_block(self, t_project, api_client):  # noqa: D102
        rows = [
            {
                "name": "Alice Doe",
                "email": "alice@example.com",
                "block_name": "Ba3",
                "track_name": "Track A",
                "student_number": "20240001",
            },
            {
                "name": "Bob Smith",
                "email": "bob@example.com",
                "block_name": "Ba2",
                "track_name": "Track A",
                "student_number": "20240002",
            },
        ]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(
            url,
            {"file": _xlsx_file(rows), "dry_run": "true"},
            format="multipart",
        )

        assert response.status_code == status.OK
        data = response.json()
        assert data["total_rows"] == 2
        assert data["valid_count"] == 1
        assert data["error_count"] == 1
        assert data["errors"][0]["row"] == 3
        assert "Ba2" in data["errors"][0]["message"]

    def test_bulk_import_creates_students(self, t_project, api_client, t_office_member):  # noqa: D102
        rows = [
            {
                "name": "Dave Doe",
                "email": "dave@example.com",
                "block_name": "Ba3",
                "track_name": "Track A",
                "student_number": "20240004",
            },
            {
                "name": "Eve Smith",
                "email": "eve@example.com",
                "block_name": "Ma1",
                "track_name": "Track A",
                "student_number": "20240005",
            },
        ]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])

        response = api_client.post(
            url,
            {"file": _xlsx_file(rows), "dry_run": "false"},
            format="multipart",
        )

        assert response.status_code == status.OK
        data = response.json()
        assert data["dry_run"] is False
        assert data["created"] == 2
        assert data["skipped"] == 0
        assert Student.objects.filter(project=t_project, user__email="dave@example.com").exists()
        assert Student.objects.filter(project=t_project, user__email="eve@example.com").exists()
        # the acting office member is recorded as created_by/updated_by (audit trail)
        student = Student.objects.get(project=t_project, user__email="dave@example.com")
        assert student.created_by == t_office_member
        assert student.updated_by == t_office_member

    def test_bulk_import_skips_duplicates(self, t_project, api_client):  # noqa: D102
        rows = [
            {
                "name": "Frank Doe",
                "email": "frank@example.com",
                "block_name": "Ba3",
                "track_name": "Track A",
                "student_number": "20240006",
            },
        ]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])

        # first import creates the student
        response = api_client.post(
            url,
            {"file": _xlsx_file(rows), "dry_run": "false"},
            format="multipart",
        )
        assert response.status_code == status.OK
        assert response.json()["created"] == 1

        # second import with the same row is skipped
        response = api_client.post(
            url,
            {"file": _xlsx_file(rows), "dry_run": "false"},
            format="multipart",
        )
        assert response.status_code == status.OK
        data = response.json()
        assert data["created"] == 0
        assert data["skipped"] == 1

        assert Student.objects.filter(project=t_project, user__email="frank@example.com").count() == 1

    def test_bulk_import_template(self, t_project, api_client):  # noqa: D102
        url = reverse("v1:project-bulk-import-template", args=[t_project.education_id, t_project.id])
        response = api_client.get(url)

        assert response.status_code == status.OK
        assert "spreadsheet" in response.headers["Content-Type"]
        assert len(response.content) > 0

        # the buffer is a valid xlsx with a Students and a Reference sheet
        df = pl.read_excel(BytesIO(response.content), sheet_name="Students", engine="openpyxl")
        assert "name" in df.columns
        assert "email" in df.columns
        assert "block_name" in df.columns

        reference = pl.read_excel(BytesIO(response.content), sheet_name="Reference", engine="openpyxl")
        assert "type" in reference.columns
        assert "name" in reference.columns
        assert reference.height > 0

    def test_bulk_import_no_file(self, t_project, api_client):  # noqa: D102
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"dry_run": "true"}, format="multipart")
        assert response.status_code == status.BAD_REQUEST
        assert "file" in response.json()

    def test_bulk_import_dry_run_default_is_preview(self, t_project, api_client):  # noqa: D102
        # no dry_run field => defaults to preview (dry_run=true), no creation
        rows = [
            {
                "name": "Grace Doe",
                "email": "grace@example.com",
                "block_name": "Ba3",
                "track_name": "Track A",
                "student_number": "20240007",
            }
        ]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"file": _xlsx_file(rows)}, format="multipart")
        assert response.status_code == status.OK
        data = response.json()
        assert data["dry_run"] is True
        assert Student.objects.filter(project=t_project, user__email="grace@example.com").count() == 0

    def test_bulk_import_empty_name(self, t_project, api_client):  # noqa: D102
        rows = [{"name": "", "email": "henry@example.com", "block_name": "Ba3", "student_number": "20240008"}]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"file": _xlsx_file(rows), "dry_run": "true"}, format="multipart")
        assert response.status_code == status.OK
        data = response.json()
        assert data["error_count"] == 1
        assert data["valid_count"] == 0
        assert "Name" in data["errors"][0]["message"]
        assert data["errors"][0]["row"] == 2

    def test_bulk_import_invalid_email(self, t_project, api_client):  # noqa: D102
        rows = [{"name": "Ivy Doe", "email": "not-an-email", "block_name": "Ba3", "student_number": "20240009"}]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"file": _xlsx_file(rows), "dry_run": "true"}, format="multipart")
        assert response.status_code == status.OK
        data = response.json()
        assert data["error_count"] == 1
        assert data["valid_count"] == 0
        assert "email" in data["errors"][0]["message"].lower()

    def test_bulk_import_student_number_too_long(self, t_project, api_client):  # noqa: D102
        rows = [
            {
                "name": "Jack Doe",
                "email": "jack@example.com",
                "block_name": "Ba3",
                "student_number": "123456789",
            }
        ]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"file": _xlsx_file(rows), "dry_run": "true"}, format="multipart")
        assert response.status_code == status.OK
        data = response.json()
        assert data["error_count"] == 1
        assert data["valid_count"] == 0
        assert "8" in data["errors"][0]["message"]

    def test_bulk_import_missing_track_name_required_when_multiple_tracks(self, t_project, api_client):  # noqa: D102
        # audiology fixture has 2 tracks (Track A, Track B) => track_name is required
        rows = [{"name": "Karl Doe", "email": "karl@example.com", "block_name": "Ba3", "student_number": "20240010"}]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"file": _xlsx_file(rows), "dry_run": "true"}, format="multipart")
        assert response.status_code == status.OK
        data = response.json()
        assert data["error_count"] == 1
        assert data["valid_count"] == 0
        assert "track" in data["errors"][0]["message"].lower()

    def test_bulk_import_single_track_auto_assigned(self, t_project, api_client):  # noqa: D102
        # remove all but one track so the education has exactly one => track auto-assigned even if column absent
        from metis.models import Track

        single_track = Track.objects.filter(program__education=t_project.education).first()
        Track.objects.filter(program__education=t_project.education).exclude(pk=single_track.pk).delete()
        rows = [{"name": "Nora Doe", "email": "nora@example.com", "block_name": "Ba3", "student_number": "20240014"}]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"file": _xlsx_file(rows), "dry_run": "false"}, format="multipart")
        assert response.status_code == status.OK
        data = response.json()
        assert data["created"] == 1
        student = Student.objects.get(project=t_project, user__email="nora@example.com")
        assert student.track == single_track

    def test_bulk_import_missing_student_number_column(self, t_project, api_client):  # noqa: D102
        # student_number is a required column; absent entirely => 400 columns error
        rows = [{"name": "Karl Doe", "email": "karl@example.com", "block_name": "Ba3"}]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"file": _xlsx_file(rows), "dry_run": "true"}, format="multipart")
        assert response.status_code == status.BAD_REQUEST
        assert "columns" in response.json()

    def test_bulk_import_empty_student_number_errors(self, t_project, api_client):  # noqa: D102
        rows = [{"name": "Lena Doe", "email": "lena@example.com", "block_name": "Ba3", "student_number": ""}]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"file": _xlsx_file(rows), "dry_run": "true"}, format="multipart")
        assert response.status_code == status.OK
        data = response.json()
        assert data["error_count"] == 1
        assert data["valid_count"] == 0
        assert "student number" in data["errors"][0]["message"].lower()

    def test_bulk_import_ambiguous_block_name(self, t_project, api_client):  # noqa: D102
        # add a second program in the same education with a block sharing the name "Ba3"
        other_program = Program.objects.create(
            education=t_project.education,
            name="Audiology (duplicate-block)",
            valid_from=date(2020, 1, 1),
            valid_until=date(2030, 12, 31),
        )
        ProgramBlock.objects.create(program=other_program, name="Ba3", position=1)

        rows = [
            {
                "name": "Leo Doe",
                "email": "leo@example.com",
                "block_name": "Ba3",
                "track_name": "Track A",
                "student_number": "20240011",
            }
        ]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"file": _xlsx_file(rows), "dry_run": "true"}, format="multipart")
        assert response.status_code == status.OK
        data = response.json()
        assert data["error_count"] == 1
        assert data["valid_count"] == 0
        assert "Ambiguous" in data["errors"][0]["message"]
        assert "Ba3" in data["errors"][0]["message"]

    def test_bulk_import_missing_students_sheet(self, t_project, api_client):  # noqa: D102
        # xlsx with a sheet named differently than "Students"
        rows = [
            {
                "name": "Mia Doe",
                "email": "mia@example.com",
                "block_name": "Ba3",
                "track_name": "Track A",
                "student_number": "20240012",
            }
        ]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(
            url,
            {"file": _xlsx_file(rows, sheet="WrongSheet"), "dry_run": "true"},
            format="multipart",
        )
        assert response.status_code == status.BAD_REQUEST
        assert "columns" in response.json()

    def test_bulk_import_reverse_name(self, t_project, api_client):  # noqa: D102
        # UGent data commonly uses "Surname, First" — should be normalized to "First Surname".
        rows = [
            {
                "name": "Doe, John",
                "email": "johndoe@example.com",
                "block_name": "Ba3",
                "track_name": "Track A",
                "student_number": "20240013",
            }
        ]
        url = reverse("v1:project-bulk-import", args=[t_project.education_id, t_project.id])
        response = api_client.post(url, {"file": _xlsx_file(rows), "dry_run": "false"}, format="multipart")
        assert response.status_code == status.OK
        data = response.json()
        assert data["created"] == 1
        user = User.objects.get(email="johndoe@example.com")
        assert user.first_name == "John"
        assert user.last_name == "Doe"
