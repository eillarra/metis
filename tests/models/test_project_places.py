"""Tests for the project place validation rules."""

import pytest
from django.core.exceptions import ValidationError

from tests._factories import PlaceFactory, ProjectFactory, ProjectPlaceFactory


pytestmark = pytest.mark.django_db


def test_offering_an_umbrella_place_is_refused():
    """An umbrella place cannot be offered to a project as a project place."""
    project = ProjectFactory()
    project_place = ProjectPlaceFactory(
        project=project, place=PlaceFactory(education=project.education, is_umbrella=True)
    )

    with pytest.raises(ValidationError, match="cannot be offered to a project"):
        project_place.clean()


def test_offering_a_foreign_place_is_refused():
    """A place of another education cannot be offered to a project."""
    project_place = ProjectPlaceFactory()

    with pytest.raises(ValidationError, match="not available for this education"):
        project_place.clean()
