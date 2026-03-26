import pytest
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse

from metis.models.rel.forms import InfoSheet
from metis.models.stages.questionings import Questioning
from tests._factories.places import PlaceFactory
from tests._factories.stages.projects import PeriodFactory, ProjectFactory
from tests._factories.stages.questionings import QuestioningFactory


@pytest.mark.django_db
def test_post_save_info_sheet_skips_when_no_project_place():
    """Regression test for METIS-BACKEND-63.

    Saving an InfoSheet for a place that belongs to an education with an active
    PROJECT_PLACE_INFORMATION questioning, but has no ProjectPlace record for that
    project, must not raise ProjectPlace.DoesNotExist.
    """
    project = ProjectFactory()
    place = PlaceFactory(education=project.education)

    # Active questioning for that education — place has NO ProjectPlace for this project
    QuestioningFactory(project=project, type=Questioning.PROJECT_PLACE_INFORMATION)

    # Saving an InfoSheet for the place must not raise
    InfoSheet.objects.create(
        content_type=ContentType.objects.get_for_model(place),
        object_id=place.id,
        data={"foo": "bar"},
        version=1,
    )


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
