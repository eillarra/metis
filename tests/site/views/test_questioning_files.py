from io import BytesIO
from unittest.mock import patch

import polars as pl
import pytest
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils.html import escape

from metis.models import ProjectPlace, Questioning, Student
from tests._factories.places import PlaceFactory
from tests._factories.rel import FormResponseFactory
from tests._factories.stages.project_places import ProjectPlaceFactory
from tests._factories.stages.questionings import QuestioningFactory
from tests._factories.stages.students import StudentFactory
from tests._factories.users import UserFactory


QUESTIONING_TYPES = [Questioning.PROJECT_PLACE_INFORMATION, Questioning.STUDENT_INFORMATION, Questioning.CUSTOM_FORM]
# the types whose PDF shows the object each response is about
QUESTIONING_TYPES_WITH_TARGET_IN_PDF = [Questioning.PROJECT_PLACE_INFORMATION, Questioning.STUDENT_INFORMATION]
FORM_DEFINITION = {
    "fieldsets": [{"fields": [{"type": "text", "code": "remarks", "label": {"nl": "Opmerkingen", "en": "Remarks"}}]}]
}


@pytest.fixture(autouse=True)
def pdf_writer():
    """Skip the PDF layout, which is slow: the template that reads the responses is still rendered."""
    with patch("metis.services.file_generator.pdf.HTML") as writer:
        yield writer


def _create_target(questioning: Questioning) -> ProjectPlace | Student:
    """Create the object a response to this questioning is about."""
    if questioning.type == Questioning.STUDENT_INFORMATION:
        return StudentFactory(project=questioning.project)
    place = PlaceFactory(education=questioning.project.education)
    return ProjectPlaceFactory(project=questioning.project, place=place)


def _add_responses(questioning: Questioning, count: int) -> list[ProjectPlace | Student]:
    """Add `count` responses, each about another object and given by another user. Returns the objects."""
    targets = [_create_target(questioning) for _ in range(count)]
    for target in targets:
        FormResponseFactory(
            questioning=questioning, content_object=target, created_by=UserFactory(), data={"remarks": "ok"}
        )
    return targets


def _count_queries(client: Client, url: str) -> int:
    with CaptureQueriesContext(connection) as queries:
        response = client.get(url)
    assert response.status_code == 200
    return len(queries)


@pytest.fixture
def questioning_url(t_project):
    """Return a function that creates a questioning and the URL of its file."""

    def create(questioning_type: str, file_type: str) -> tuple[Questioning, str]:
        questioning = QuestioningFactory(project=t_project, type=questioning_type, form_definition=FORM_DEFINITION)
        url = reverse("questioning_file", kwargs={"questioning_id": questioning.id, "file_type": file_type})
        return questioning, url

    return create


@pytest.mark.django_db
@pytest.mark.parametrize("file_type", ["pdf", "xlsx"])
@pytest.mark.parametrize("questioning_type", QUESTIONING_TYPES)
def test_questioning_file_queries_do_not_depend_on_response_count(
    client, t_office_member, questioning_url, questioning_type, file_type
):
    """Regression test for METIS-BACKEND-8Q.

    Every response used to cost extra queries (its creator and the object it is about), so large
    questionings made the export crawl.
    """
    questioning, url = questioning_url(questioning_type, file_type)
    client.force_login(t_office_member)
    _add_responses(questioning, 2)

    client.get(url)  # warm up the per-process content type cache
    queries_for_few = _count_queries(client, url)
    _add_responses(questioning, 4)
    queries_for_many = _count_queries(client, url)

    assert queries_for_many == queries_for_few


@pytest.mark.django_db
@pytest.mark.parametrize("questioning_type", QUESTIONING_TYPES_WITH_TARGET_IN_PDF)
def test_questioning_pdf_lists_every_response(client, t_office_member, questioning_url, questioning_type, pdf_writer):
    """The PDF shows the object each response is about."""
    questioning, url = questioning_url(questioning_type, "pdf")
    targets = _add_responses(questioning, 3)
    client.force_login(t_office_member)

    response = client.get(url)

    assert response.status_code == 200
    html = pdf_writer.call_args.kwargs["string"]
    assert html.count('class="metis__form-response"') == len(targets)
    assert all(escape(str(target)) in html for target in targets)


@pytest.mark.django_db
@pytest.mark.parametrize("questioning_type", QUESTIONING_TYPES)
def test_questioning_xlsx_lists_every_response(client, t_office_member, questioning_url, questioning_type):
    """The Excel file has a row for the object each response is about."""
    questioning, url = questioning_url(questioning_type, "xlsx")
    targets = _add_responses(questioning, 3)
    client.force_login(t_office_member)

    response = client.get(url)

    assert response.status_code == 200
    rows = pl.read_excel(BytesIO(response.content), engine="openpyxl")
    assert sorted(rows["obj"].to_list()) == sorted(str(target) for target in targets)


@pytest.mark.django_db
def test_questioning_file_requires_education_office_member(client, t_random_user, questioning_url):
    """Users that cannot manage the project don't get the file."""
    _, url = questioning_url(Questioning.PROJECT_PLACE_INFORMATION, "xlsx")
    client.force_login(t_random_user)

    assert client.get(url).status_code == 403


@pytest.mark.django_db
def test_questioning_file_rejects_unknown_file_type(client, t_office_member, questioning_url):
    """Only PDF and Excel files can be generated."""
    _, url = questioning_url(Questioning.PROJECT_PLACE_INFORMATION, "docx")
    client.force_login(t_office_member)

    assert client.get(url).status_code == 400
