import pytest
from django.core.signing import Signer

from tests._factories import UserFactory
from tests._factories.stages.project_places import ProjectPlaceFactory
from tests._factories.stages.questionings import QuestioningFactory


@pytest.mark.django_db
def test_questioning_get_confirm_uptodate_url_with_project_place():
    """Test generating the confirmation URL for a project place."""
    questioning = QuestioningFactory()
    project_place = ProjectPlaceFactory(project=questioning.project)

    url = questioning.get_confirm_uptodate_url(project_place)

    signer = Signer()
    token = url.split("/")[-2]  # Extract token from URL
    original = signer.unsign(token)
    assert original == f"{questioning.id}:{project_place.id}"


@pytest.mark.django_db
def test_questioning_get_confirm_uptodate_url_with_place():
    """Test generating the confirmation URL for a place (should resolve to project place)."""
    questioning = QuestioningFactory()
    project_place = ProjectPlaceFactory(project=questioning.project)

    url = questioning.get_confirm_uptodate_url(project_place.place)

    signer = Signer()
    token = url.split("/")[-2]  # Extract token from URL
    original = signer.unsign(token)
    # It should use project_place.id, NOT place.id
    assert original == f"{questioning.id}:{project_place.id}"


@pytest.mark.django_db
def test_questioning_get_confirm_uptodate_url_with_user():
    """Test that the confirming user is signed into the token."""
    questioning = QuestioningFactory()
    project_place = ProjectPlaceFactory(project=questioning.project)
    user = UserFactory()

    url = questioning.get_confirm_uptodate_url(project_place.place, user=user)

    signer = Signer()
    token = url.split("/")[-2]  # Extract token from URL
    original = signer.unsign(token)
    assert original == f"{questioning.id}:{project_place.id}:{user.id}"
