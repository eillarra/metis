from unittest.mock import patch

import pytest
from django.urls import reverse

from metis.models import Questioning
from tests._factories import PeriodFactory, ProjectFactory
from tests._factories.stages.questionings import QuestioningFactory
from tests._factories.stages.students import StudentFactory


pytestmark = pytest.mark.site


@pytest.fixture(autouse=True)
def pdf_writer():
    """Skip the PDF layout, which is slow."""
    with patch("metis.services.file_generator.pdf.HTML") as writer:
        yield writer


@pytest.fixture
def places_pdf_url(t_project) -> str:
    """Return the project places PDF URL of a questioning period of t_project."""
    period = t_project.periods.first()
    QuestioningFactory(project=t_project, type=Questioning.PROJECT_PLACE_INFORMATION, period=period)
    return reverse(
        "student_area_report",
        kwargs={"education_code": t_project.education.code, "period_id": period.id, "file_type": "pdf"},
    )


@pytest.mark.django_db
def test_student_can_open_places_pdf(client, t_project, places_pdf_url):
    """Students of the education can open the project places PDF."""
    student = StudentFactory(project=t_project)
    client.force_login(student.user)

    assert client.get(places_pdf_url).status_code == 200


@pytest.mark.django_db
def test_education_office_member_can_open_places_pdf(client, t_office_member, places_pdf_url):
    """The education office can open the PDF to preview what students see."""
    client.force_login(t_office_member)

    assert client.get(places_pdf_url).status_code == 200


@pytest.mark.django_db
def test_period_of_another_education_is_not_disclosed(client, t_project, t_second_education):
    """A period from another education cannot be read through this education's URL."""
    foreign_project = ProjectFactory(education=t_second_education)
    foreign_period = PeriodFactory(project=foreign_project)
    QuestioningFactory(project=foreign_project, type=Questioning.PROJECT_PLACE_INFORMATION, period=foreign_period)
    student = StudentFactory(project=t_project)
    client.force_login(student.user)
    url = reverse(
        "student_area_report",
        kwargs={"education_code": t_project.education.code, "period_id": foreign_period.id, "file_type": "pdf"},
    )

    assert client.get(url).status_code == 404


@pytest.mark.django_db
def test_period_without_places_questioning_is_not_found(client, t_project):
    """A period with only another questioning type has no places PDF."""
    period = PeriodFactory(project=t_project)
    QuestioningFactory(project=t_project, type=Questioning.STUDENT_TOPS, period=period)
    student = StudentFactory(project=t_project)
    client.force_login(student.user)
    url = reverse(
        "student_area_report",
        kwargs={"education_code": t_project.education.code, "period_id": period.id, "file_type": "pdf"},
    )

    assert client.get(url).status_code == 404


@pytest.mark.django_db
def test_office_member_of_another_education_is_forbidden(client, t_random_office_member, places_pdf_url):
    """Office members of another education cannot open the PDF."""
    client.force_login(t_random_office_member)

    assert client.get(places_pdf_url).status_code == 403


@pytest.mark.django_db
def test_random_user_is_forbidden(client, t_random_user, places_pdf_url):
    """Users that are neither students nor office members cannot open the PDF."""
    client.force_login(t_random_user)

    assert client.get(places_pdf_url).status_code == 403


@pytest.mark.django_db
def test_anonymous_user_is_redirected_to_login(client, places_pdf_url):
    """Anonymous users are sent to the login page."""
    response = client.get(places_pdf_url)

    assert response.status_code == 302
