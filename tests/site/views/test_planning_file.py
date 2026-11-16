"""Tests for the planning Excel file endpoint."""

from io import BytesIO

import polars as pl
import pytest
from django.urls import reverse

from metis.models import Questioning
from tests._fixtures.planner import add_places, add_student, create_tops_questioning


def _planning_url(questioning: Questioning, query: str = "") -> str:
    """Return the planning file URL for a questioning."""
    url = reverse("planning_file", kwargs={"questioning_id": questioning.id})
    return f"{url}{query}"


@pytest.mark.django_db
def test_planning_file_skips_student_without_tops(client, t_project, t_office_member):
    """Regression METIS-BACKEND-8W: no 500 for a first-choice student without tops."""
    questioning = create_tops_questioning(project=t_project)
    places = add_places(questioning, ["Place A", "Place B"])
    add_student(questioning, response_data={"tops": [places[0].id, places[1].id]})
    student_without_tops = add_student(questioning)
    client.force_login(t_office_member)

    response = client.get(_planning_url(questioning, f"?s_first={student_without_tops.id}"))

    assert response.status_code == 200
    configuration = pl.read_excel(BytesIO(response.content), sheet_name="Configuration", engine="openpyxl")
    notes = dict(zip(configuration["key"].to_list(), configuration["value"].to_list(), strict=True))
    assert str(student_without_tops.id) in notes["note_1"]


@pytest.mark.django_db
def test_planning_file_rejects_student_outside_target_group(client, t_project, t_office_member):
    """An option naming a student outside the target group is a bad request, not a server error."""
    questioning = create_tops_questioning(project=t_project)
    add_places(questioning, ["Place A", "Place B"])
    client.force_login(t_office_member)

    response = client.get(_planning_url(questioning, "?s_first=999999"))

    assert response.status_code == 400
