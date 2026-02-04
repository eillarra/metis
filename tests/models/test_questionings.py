import pytest
from django.urls import reverse

from tests._factories.stages.projects import PeriodFactory
from tests._factories.stages.questionings import QuestioningFactory


@pytest.mark.django_db
def test_questioning_get_places_pdf():
    """Test generating the PDF URL for a questioning."""
    period = PeriodFactory()
    questioning = QuestioningFactory(project=period.project, period=period)

    url = questioning.get_places_pdf()

    expected_url = reverse(
        "student_area_report",
        kwargs={
            "education_code": questioning.project.education.code,
            "period_id": period.id,
            "file_type": "pdf",
        },
    )
    assert url == expected_url
    assert url.endswith(f"/files/p/{period.id}/project_place_information.pdf")


@pytest.mark.django_db
def test_questioning_get_places_pdf_no_period():
    """Test get_places_pdf when no period is associated."""
    questioning = QuestioningFactory(period=None)
    assert questioning.get_places_pdf() == ""
