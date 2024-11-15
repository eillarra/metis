import pytest

from metis.services.form_builder.tops import validate_tops_form_response
from metis.utils.factories import PlaceFactory, ProjectFactory, ProjectPlaceFactory
from metis.utils.factories.rel import AddressFactory


@pytest.fixture
def project(db):
    """Return a project."""
    project = ProjectFactory()

    for num in range(5):
        random_postcode = ["9000", "9001", "9002"][num % 3]
        place = PlaceFactory(id=num + 101, education=project.education)
        AddressFactory(id=num + 101, content_object=place, postcode=random_postcode)
        ProjectPlaceFactory(id=num + 101, project=project, place=place)

    for num in range(5):
        place = PlaceFactory(id=num + 201, education=project.education)
        AddressFactory(id=num + 201, content_object=place, postcode="2000")
        ProjectPlaceFactory(id=num + 201, project=project, place=place)

    for num in range(5):
        place = PlaceFactory(id=num + 301, education=project.education)
        AddressFactory(id=num + 301, content_object=place, postcode="3000")
        ProjectPlaceFactory(id=num + 301, project=project, place=place)

    return project


@pytest.fixture
def form_definition():
    """Return a form definition for tops."""
    return {
        "type": "project_places",
        "num_tops": 5,
        "constraints": [
            {"code": "postcodes", "postcodes": ["9000", "9001", "9002"], "limit": 3},
            {"code": "postcodes", "postcodes": ["2000"], "limit": 4},
        ],
    }


@pytest.mark.parametrize(
    "data",
    [
        {"tops": [101, 102, 103, 104, 105]},
        {"tops": [201, 202, 203, 204, 205]},
        {"tops": [101, 102, 103, 104, 205]},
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
        {"tops": [101, 102, 203, 204, 205]},
        {"tops": [101, 102, 203, 204, 205]},
        {"tops": [101, 202, 203, 204, 205]},
        {"tops": [101, 202, 203, 304, 305]},
        {"tops": [301, 302, 303, 304, 305]},
    ],
)
@pytest.mark.unit
def test_response_is_valid(project, form_definition, data):
    """Test that a valid form response doesn't raise an exception."""
    validate_tops_form_response(form_definition, data, project)
