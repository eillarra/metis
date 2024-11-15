import pytest

from metis.services.form_builder.tops import validate_tops_form_response
from metis.utils.factories import PlaceFactory, PlaceLocationFactory, ProjectFactory, ProjectPlaceFactory


@pytest.fixture
def project(db):
    """Return a project."""
    project = ProjectFactory()
    location_a = PlaceLocationFactory(education=project.education, code="A", name="Location A")
    location_b = PlaceLocationFactory(education=project.education, code="B", name="Location B")
    location_c = PlaceLocationFactory(education=project.education, code="C", name="Location C")

    for num in range(5):
        place = PlaceFactory(id=num + 101, education=project.education, location=location_a)
        ProjectPlaceFactory(id=num + 101, project=project, place=place)

    for num in range(5):
        place = PlaceFactory(id=num + 201, education=project.education, location=location_b)
        ProjectPlaceFactory(id=num + 201, project=project, place=place)

    for num in range(5):
        place = PlaceFactory(id=num + 301, education=project.education, location=location_c)
        ProjectPlaceFactory(id=num + 301, project=project, place=place)

    return project


@pytest.fixture
def form_definition():
    """Return a form definition for tops."""
    return {
        "type": "project_places",
        "num_tops": 5,
        "constraints": [
            {"code": "locations", "location_codes": ["A"], "limit": 3},
            {"code": "locations", "location_codes": ["B"], "limit": 2},
        ],
    }


@pytest.mark.parametrize(
    "data",
    [
        {"tops": [101, 102, 103, 204, 105]},
        {"tops": [201, 202, 203, 204, 205]},
        {"tops": [101, 102, 203, 204, 205]},
    ],
)
@pytest.mark.unit
def test_response_is_invalid(project, form_definition, data):
    """Test that an invalid form response raises a ValueError."""
    with pytest.raises(ValueError):
        validate_tops_form_response(form_definition, data, project)


@pytest.mark.parametrize(
    "data",
    [
        {"tops": [101, 102, 103, 204, 205]},
        {"tops": [101, 102, 203, 204, 305]},
        {"tops": [101, 102, 203, 304, 305]},
        {"tops": [101, 202, 303, 304, 305]},
        {"tops": [301, 302, 303, 304, 305]},
    ],
)
@pytest.mark.unit
def test_response_is_valid(project, form_definition, data):
    """Test that a valid form response doesn't raise an exception."""
    validate_tops_form_response(form_definition, data, project)
