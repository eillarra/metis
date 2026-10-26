"""Tests for the umbrella place rules."""

from importlib import import_module

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError
from rest_framework.test import APIRequestFactory

from metis.api.serializers import PlaceSerializer
from metis.models import Link
from tests._factories import (
    ContactFactory,
    PlaceFactory,
    PlaceLocationFactory,
    PlaceTypeFactory,
    ProjectFactory,
    ProjectPlaceFactory,
)


@pytest.fixture
def place_type():
    return PlaceTypeFactory(name="Hospital")


@pytest.fixture
def uz(place_type):
    return PlaceFactory(name="UZ", type=place_type, education=place_type.education, is_umbrella=True)


@pytest.mark.django_db
def test_institution_website(uz):
    assert uz.website is None
    Link.objects.create(url="https://www.uzgent.be/", type=Link.WEBSITE, content_object=uz)
    assert uz.website == "https://www.uzgent.be/"


@pytest.mark.django_db
def test_institution_children(uz, place_type):
    PlaceFactory(name="Ward 1", parent=uz, type=place_type, education=place_type.education)
    PlaceFactory(name="Ward 2", parent=uz, type=place_type, education=place_type.education)
    assert uz.children.count() == 2


@pytest.fixture
def umbrella(db):
    """Return an umbrella place."""
    return PlaceFactory(name="Umbrella", is_umbrella=True)


@pytest.fixture
def member(umbrella):
    """Return a member place of the umbrella."""
    return PlaceFactory(name="Member", parent=umbrella, education=umbrella.education)


@pytest.fixture
def umbrella_admin(umbrella):
    """Return the user of an admin contact of the umbrella place."""
    return ContactFactory(place=umbrella, is_admin=True).user


@pytest.fixture
def request_for():
    """Return a factory building a request for a user."""

    def build(user):
        request = APIRequestFactory().get("/")
        request.user = user
        return request

    return build


@pytest.mark.django_db
def test_place_cannot_be_its_own_umbrella(umbrella):
    """A place cannot be its own umbrella place."""
    umbrella.parent = umbrella

    with pytest.raises(ValidationError, match="own umbrella place"):
        umbrella.clean()


@pytest.mark.django_db
def test_umbrella_cannot_have_an_umbrella(umbrella, member):
    """An umbrella place cannot have an umbrella place of its own."""
    outer = PlaceFactory(name="Outer", parent=umbrella, education=umbrella.education)
    umbrella.parent = outer

    with pytest.raises(ValidationError, match="umbrella place of its own"):
        umbrella.clean()


@pytest.mark.django_db
def test_place_with_members_cannot_be_a_member(umbrella, member):
    """A place with member places cannot become a member place itself."""
    other = PlaceFactory(name="Other", education=umbrella.education)
    umbrella.parent = other

    with pytest.raises(ValidationError, match="member place itself"):
        umbrella.clean()


@pytest.mark.django_db
def test_umbrella_place_cannot_be_offered_to_a_project(umbrella):
    """A place that is offered to a project cannot become an umbrella place."""
    ProjectPlaceFactory(project=ProjectFactory(education=umbrella.education), place=umbrella)

    with pytest.raises(ValidationError, match="cannot be offered to a project"):
        umbrella.clean()


@pytest.mark.django_db
def test_member_place_accepts_umbrella(umbrella, member):
    """A place of the same education may be linked to an umbrella place."""
    member.clean()
    assert member.parent == umbrella


@pytest.mark.django_db
def test_user_is_admin_of_own_place(umbrella, member):
    """A contact with the admin flag is an admin of its own place."""
    contact = ContactFactory(place=member, is_admin=True)

    assert member.user_is_admin(contact.user)
    assert umbrella.user_is_admin(contact.user) is False


@pytest.mark.django_db
def test_umbrella_admin_is_not_admin_of_member_place(umbrella, member):
    """An admin of an umbrella place has no rights on its member places."""
    contact = ContactFactory(place=umbrella, is_admin=True)

    assert member.user_is_admin(contact.user) is False
    assert umbrella.user_is_admin(contact.user)


@pytest.mark.django_db
def test_admin_of_other_place_is_not_admin(umbrella, member):
    """An admin of an unrelated place is no admin of another place."""
    other = PlaceFactory(name="Other", education=umbrella.education)
    contact = ContactFactory(place=other, is_admin=True)

    assert member.user_is_admin(contact.user) is False
    assert umbrella.user_is_admin(contact.user) is False


@pytest.mark.api
class TestPlaceChildren:
    """The member places of a place are only listed for the callers that ask for them."""

    def test_children_listed_when_asked_for(self, umbrella, member, umbrella_admin, request_for):
        """A caller that asks for the member places gets them, with their location."""
        location = PlaceLocationFactory(education=umbrella.education)
        member.location = location
        member.save()
        request = request_for(umbrella_admin)
        data = PlaceSerializer(umbrella, context={"request": request, "with_children": True}).data

        assert data["children"] == [
            {
                "id": member.id,
                "name": member.name,
                "code": member.code,
                "location": location.id,
                "location_name": location.name,
            }
        ]

    def test_children_not_listed_by_default(self, umbrella, member, umbrella_admin, request_for):
        """A caller that does not ask for the member places gets none."""
        request = request_for(umbrella_admin)
        data = PlaceSerializer(umbrella, context={"request": request}).data

        assert data["children"] == []


@pytest.mark.django_db
class TestUmbrellaContacts:
    """Umbrella places only carry admins."""

    def test_contact_of_an_umbrella_place_cannot_be_a_mentor(self, umbrella):
        """A contact of an umbrella place may not keep the mentor flag."""
        contact = ContactFactory(place=umbrella, is_admin=True, is_mentor=True)

        with pytest.raises(ValidationError, match="cannot be a mentor"):
            contact.clean()

    def test_contact_of_an_umbrella_place_must_be_an_admin(self, umbrella):
        """A contact of an umbrella place may not lose the admin flag."""
        contact = ContactFactory(place=umbrella, is_admin=False, is_mentor=False)

        with pytest.raises(ValidationError, match="must be an admin"):
            contact.clean()

    def test_contact_of_a_member_place_may_be_a_mentor(self, member):
        """A member place keeps mentors."""
        contact = ContactFactory(place=member, is_mentor=True)

        contact.clean()

    def test_migration_clears_the_mentor_flag_of_umbrella_contacts(self, umbrella, member):
        """The data migration unsets the mentor flag, but leaves member places alone."""
        migration = import_module("metis.migrations.0086_unset_umbrella_mentors")
        umbrella_contact = ContactFactory(place=umbrella, is_admin=True, is_mentor=True)
        member_contact = ContactFactory(place=member, is_admin=False, is_mentor=True)

        migration.unset_umbrella_mentors(django_apps, None)

        umbrella_contact.refresh_from_db()
        member_contact.refresh_from_db()
        assert umbrella_contact.is_admin is True
        assert umbrella_contact.is_mentor is False
        assert member_contact.is_mentor is True
