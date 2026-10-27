import pytest
from django.contrib.contenttypes.models import ContentType
from django.core.signing import Signer
from django.urls import reverse

from metis.models import FormResponse, InfoSheet
from tests._factories import ContactFactory, UserFactory
from tests._factories.stages.project_places import ProjectPlaceFactory
from tests._factories.stages.questionings import QuestioningFactory


@pytest.mark.django_db
def test_confirm_uptodate_success(client):
    """Test successful confirmation of info sheet uptodate status."""
    # Setup
    questioning = QuestioningFactory()
    project_place = ProjectPlaceFactory(project=questioning.project)
    place = project_place.place
    admin = UserFactory()
    ContactFactory(place=place, user=admin, is_admin=True)

    # Create an InfoSheet for the place
    info_sheet_data = {"some": "data", "test": True}
    InfoSheet.objects.create(
        content_type=ContentType.objects.get_for_model(place), object_id=place.id, data=info_sheet_data, version=1
    )

    # Generate URL
    url = questioning.get_confirm_uptodate_url(place, user=admin)

    # Execute request
    response = client.get(url)

    # Checks
    assert response.status_code == 200
    assert "confirming that your information" in response.content.decode()

    # Verify FormResponse creation
    form_response = FormResponse.objects.filter(
        questioning=questioning,
        content_type=ContentType.objects.get_for_model(project_place),
        object_id=project_place.id,
    ).first()

    assert form_response is not None
    assert form_response.data == info_sheet_data
    assert form_response.updated_by == admin


@pytest.mark.django_db
def test_confirm_uptodate_no_infosheet(client):
    """Test confirmation when no InfoSheet exists (should verify empty data)."""
    questioning = QuestioningFactory()
    project_place = ProjectPlaceFactory(project=questioning.project)
    place = project_place.place

    url = questioning.get_confirm_uptodate_url(place)

    response = client.get(url)

    assert response.status_code == 200

    form_response = FormResponse.objects.filter(
        questioning=questioning,
        content_type=ContentType.objects.get_for_model(project_place),
        object_id=project_place.id,
    ).first()

    assert form_response is not None
    assert form_response.data == {}


@pytest.mark.django_db
def test_confirm_uptodate_update_existing(client):
    """Test that existing FormResponse is updated."""
    questioning = QuestioningFactory()
    project_place = ProjectPlaceFactory(project=questioning.project)
    place = project_place.place

    # Initial InfoSheet and FormResponse
    info_sheet = InfoSheet.objects.create(
        content_type=ContentType.objects.get_for_model(place), object_id=place.id, data={"v": 1}, version=1
    )

    FormResponse.objects.create(
        questioning=questioning,
        content_type=ContentType.objects.get_for_model(project_place),
        object_id=project_place.id,
        data={"v": 0},  # Old data
    )

    # Update InfoSheet
    info_sheet.data = {"v": 2}
    info_sheet.save()

    url = questioning.get_confirm_uptodate_url(place)
    client.get(url)

    form_response = FormResponse.objects.get(
        questioning=questioning,
        content_type=ContentType.objects.get_for_model(project_place),
        object_id=project_place.id,
    )

    assert form_response.data == {"v": 2}


@pytest.mark.django_db
def test_confirm_uptodate_legacy_token_without_user(client):
    """Test that links sent before the user was signed in still work, without attribution."""
    questioning = QuestioningFactory()
    project_place = ProjectPlaceFactory(project=questioning.project)
    token = Signer().sign(f"{questioning.id}:{project_place.id}")

    response = client.get(reverse("questioning_confirm_uptodate", args=[token]))

    assert response.status_code == 200
    form_response = FormResponse.objects.get(questioning=questioning, object_id=project_place.id)
    assert form_response.updated_by is None


@pytest.mark.django_db
def test_confirm_uptodate_legacy_token_keeps_existing_user(client):
    """Test that a link without a user does not clear an earlier attribution."""
    questioning = QuestioningFactory()
    project_place = ProjectPlaceFactory(project=questioning.project)
    user = UserFactory()
    FormResponse.objects.create(
        questioning=questioning,
        content_type=ContentType.objects.get_for_model(project_place),
        object_id=project_place.id,
        data={},
        updated_by=user,
    )
    token = Signer().sign(f"{questioning.id}:{project_place.id}")

    response = client.get(reverse("questioning_confirm_uptodate", args=[token]))

    assert response.status_code == 200
    form_response = FormResponse.objects.get(questioning=questioning, object_id=project_place.id)
    assert form_response.updated_by == user


@pytest.mark.django_db
def test_confirm_uptodate_unknown_user_is_ignored(client):
    """Test that a user who is not a contact of the place is not recorded."""
    questioning = QuestioningFactory()
    project_place = ProjectPlaceFactory(project=questioning.project)
    outsider = UserFactory()
    token = Signer().sign(f"{questioning.id}:{project_place.id}:{outsider.id}")

    response = client.get(reverse("questioning_confirm_uptodate", args=[token]))

    assert response.status_code == 200
    form_response = FormResponse.objects.get(questioning=questioning, object_id=project_place.id)
    assert form_response.updated_by is None


@pytest.mark.django_db
def test_confirm_uptodate_invalid_token(client):
    """Test with malformed token."""
    url = reverse("questioning_confirm_uptodate", args=["invalid-token"])
    response = client.get(url)
    assert response.status_code == 400


@pytest.mark.django_db
def test_confirm_uptodate_missing_objects(client):
    """Test with valid token but deleted objects."""
    questioning = QuestioningFactory()
    project_place = ProjectPlaceFactory(project=questioning.project)

    # Sign a token manually
    signer = Signer()
    # IDs that surely don't exist
    token = signer.sign(f"{questioning.id + 999}:{project_place.id + 999}")

    url = reverse("questioning_confirm_uptodate", args=[token])
    response = client.get(url)

    assert response.status_code == 404
