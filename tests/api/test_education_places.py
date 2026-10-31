from http import HTTPStatus as status

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from tests._factories import (
    ContactFactory,
    EducationFactory,
    PlaceFactory,
    PlaceLocationFactory,
    PlaceTypeFactory,
    ProjectPlaceFactory,
    UserFactory,
)
from tests._fixtures.forms import get_audiology_place_form
from tests._fixtures.programs.config import get_basic_education_config


@pytest.fixture
def wrong_place_location(t_second_education):
    """Return a PlaceLocation instance for a different education."""
    return PlaceLocationFactory(education=t_second_education)


@pytest.fixture
def wrong_place_type(t_second_education):
    """Return a PlaceType instance for a different education."""
    return PlaceTypeFactory(education=t_second_education)


@pytest.fixture
def place_admin(db, t_place):
    """Return a User instance that is a place admin."""
    admin = ContactFactory.create(place=t_place, is_admin=True)
    return admin.user


@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "place_list": status.FORBIDDEN,
        "place_create": status.FORBIDDEN,
        "place_update": status.FORBIDDEN,
        "place_delete": status.FORBIDDEN,
        "contact_list": status.FORBIDDEN,
        "contact_create": status.FORBIDDEN,
        "contact_update": status.FORBIDDEN,
        "contact_delete": status.FORBIDDEN,
        "info_sheet_update": status.FORBIDDEN,
        "members": status.FORBIDDEN,
    }

    def _get_place_create_data(self, education):
        return {}

    def _get_place_update_data(self, education):
        return {}

    def _get_place_partial_update_data(self):
        return {"name": "Partially updated place name"}

    def _get_contact_create_data(self, place):
        return {}

    def _get_contact_update_data(self, place):
        return {}

    def _get_contact_partial_update_data(self):
        return {}

    def test_list_places(self, api_client, t_education):  # noqa: D102
        url = reverse("v1:education-place-list", args=[t_education.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["place_list"]

    def test_create_place(self, api_client, t_education):  # noqa: D102
        url = reverse("v1:education-place-list", args=[t_education.id])
        data = self._get_place_create_data(t_education)
        response = api_client.post(url, data)
        assert response.status_code == self.expected_status_codes["place_create"]

        if response.status_code == status.CREATED:
            assert response.data["code"] == data["code"]

    def test_update_place(self, api_client, t_education, t_place):  # noqa: D102
        url = reverse("v1:education-place-detail", args=[t_education.id, t_place.id])
        data = self._get_place_update_data(t_education) | {"education_id": t_place.education_id}
        response = api_client.put(url, data)
        assert response.status_code == self.expected_status_codes["place_update"]

    def test_partial_update_place(self, api_client, t_education, t_place):  # noqa: D102
        url = reverse("v1:education-place-detail", args=[t_education.id, t_place.id])
        data = self._get_place_partial_update_data()
        response = api_client.patch(url, data)
        assert response.status_code == self.expected_status_codes["place_update"]

    def test_delete_place(self, api_client, t_education):  # noqa: D102
        place = PlaceFactory(education=t_education)
        url = reverse("v1:education-place-detail", args=[t_education.id, place.id])
        response = api_client.delete(url)
        assert response.status_code == self.expected_status_codes["place_delete"]

    def test_list_contacts(self, api_client, t_education, t_place):  # noqa: D102
        url = reverse("v1:education-place-contact-list", args=[t_education.id, t_place.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["contact_list"]

    def test_create_contact(self, api_client, t_education, t_place):  # noqa: D102
        url = reverse("v1:education-place-contact-list", args=[t_education.id, t_place.id])
        data = self._get_contact_create_data(t_place)
        response = api_client.post(url, data)
        assert response.status_code == self.expected_status_codes["contact_create"]

        if response.status_code == status.CREATED:
            assert response.data["user"]["id"] == data["user_id"]

    def test_update_contact(self, api_client, t_education, t_place, t_contact):  # noqa: D102
        url = reverse("v1:education-place-contact-detail", args=[t_education.id, t_place.id, t_contact.id])
        data = self._get_contact_update_data(t_place) | {"place_id": t_place.id}
        response = api_client.put(url, data)
        assert response.status_code == self.expected_status_codes["contact_update"]

    def test_partial_update_contact(self, api_client, t_education, t_place, t_contact):  # noqa: D102
        url = reverse("v1:education-place-contact-detail", args=[t_education.id, t_place.id, t_contact.id])
        response = api_client.patch(url, self._get_contact_partial_update_data())
        assert response.status_code == self.expected_status_codes["contact_update"]

    def test_delete_contact(self, api_client, t_education, t_place, t_contact):  # noqa: D102
        url = reverse("v1:education-place-contact-detail", args=[t_education.id, t_place.id, t_contact.id])
        response = api_client.delete(url)
        assert response.status_code == self.expected_status_codes["contact_delete"]

    def test_update_info_sheet(self, api_client, t_education, t_place):  # noqa: D102
        url = reverse("v1:education-place-info-sheet", args=[t_education.id, t_place.id])
        response = api_client.post(url, {"data": {}})
        assert response.status_code == self.expected_status_codes["info_sheet_update"]

    def test_members(self, api_client, t_education, t_place):  # noqa: D102
        url = reverse("v1:education-place-members", args=[t_education.id, t_place.id])
        response = api_client.post(url, {"add": [], "remove": []})
        assert response.status_code == self.expected_status_codes["members"]


class TestForAuthenticated(TestForAnonymous):
    """Tests for authenticated users."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_random_user):  # noqa: D102
        api_client.force_authenticate(user=t_random_user)


class TestForOtherEducationOfficeMember(TestForAuthenticated):
    """Tests for an office member in another education."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_random_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_random_office_member)


class TestForPlaceAdmin(TestForAuthenticated):
    """Tests for authenticated users."""

    expected_status_codes = {
        "place_list": status.FORBIDDEN,
        "place_create": status.FORBIDDEN,
        "place_update": status.FORBIDDEN,
        "place_delete": status.FORBIDDEN,
        "contact_list": status.FORBIDDEN,
        "contact_create": status.FORBIDDEN,
        "contact_update": status.FORBIDDEN,
        "contact_delete": status.FORBIDDEN,
        "info_sheet_update": status.OK,
        "members": status.FORBIDDEN,
    }

    def _get_place_update_data(self, education):
        return {
            "education_id": education.id,
            "name": "Updated place name",
            "code": "Updated place code",
            "disciplines": [list(education.disciplines.values_list("id", flat=True))[0]],
        }

    def _get_place_partial_update_data(self):
        return {
            "name": "Updated place name",
        }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, place_admin):  # noqa: D102
        api_client.force_authenticate(user=place_admin)


class TestForOfficeMember(TestForPlaceAdmin):
    """Tests for an office member in t_education.

    Office members can manage the EducationPlace and ProjectPlaces.

    Exceptions:
    - education places added to a project (ProjectPlace) cannot be deleted anymore
    """

    expected_status_codes = {
        "place_list": status.OK,
        "place_create": status.CREATED,
        "place_update": status.OK,
        "place_delete": status.NO_CONTENT,
        "contact_list": status.OK,
        "contact_create": status.CREATED,
        "contact_update": status.OK,
        "contact_delete": status.NO_CONTENT,
        "info_sheet_update": status.OK,
        "members": status.BAD_REQUEST,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_office_member)

    def _get_place_create_data(self, education):
        return {
            "education_id": education.id,
            "name": "New place name",
            "code": "New place code",
            "disciplines": list(education.disciplines.values_list("id", flat=True)),
        }

    def _get_contact_create_data(self, place):
        return {
            "place_id": place.id,
            "user_id": UserFactory().id,  # type: ignore
        }

    def _get_contact_update_data(self, place):
        return {
            "place_id": place.id,
            "user_id": UserFactory().id,  # type: ignore
            "is_mentor": True,
        }

    def _get_contact_partial_update_data(self):
        return {
            "is_mentor": False,
        }

    def test_partial_update_wrong_data(self, api_client, t_education, t_place, wrong_place_location, wrong_place_type):  # noqa: D102
        url = reverse("v1:education-place-detail", args=[t_education.id, t_place.id])
        response = api_client.patch(url, {"location": wrong_place_location.id})
        assert response.status_code == status.BAD_REQUEST

        response = api_client.patch(url, {"type": wrong_place_type.id})
        assert response.status_code == status.BAD_REQUEST

    def test_delete_used_place(self, api_client, t_education):  # noqa: D102
        place = PlaceFactory(education=t_education)
        project = t_education.projects.first()
        project.place_set.add(ProjectPlaceFactory(place=place))
        assert project.places.filter(id=place.id).count() == 1

        url = reverse("v1:education-place-detail", args=[t_education.id, place.id])
        response = api_client.delete(url)
        assert response.status_code == status.FORBIDDEN
        assert project.places.filter(id=place.id).count() == 1

    def test_create_place_with_duplicate_code_returns_400(self, api_client, t_education, t_place):
        """Regression for METIS-BACKEND-6P.

        A second place reusing an existing ``(education, code)`` pair must be
        rejected with 400 BAD_REQUEST, not leak an unhandled IntegrityError as 500.
        """
        url = reverse("v1:education-place-list", args=[t_education.id])
        data = self._get_place_create_data(t_education)
        data["code"] = t_place.code
        response = api_client.post(url, data)
        assert response.status_code == status.BAD_REQUEST

    def test_update_place_with_duplicate_code_returns_400(self, api_client, t_education, t_place):
        """Updating a place to clash with another place's code returns 400."""
        other = PlaceFactory(education=t_education)
        url = reverse("v1:education-place-detail", args=[t_education.id, t_place.id])
        data = self._get_place_update_data(t_education) | {"code": other.code}
        response = api_client.put(url, data)
        assert response.status_code == status.BAD_REQUEST

    def test_update_place_keeps_own_code(self, api_client, t_education, t_place):
        """Patching a place without changing its code must not trip uniqueness."""
        url = reverse("v1:education-place-detail", args=[t_education.id, t_place.id])
        response = api_client.patch(url, {"name": "Renamed place"})
        assert response.status_code == status.OK
        assert response.data["name"] == "Renamed place"

    def test_place_list_does_not_query_the_umbrella_per_member_place(self, api_client, t_education):
        """The place list loads umbrellas, members and their locations in a fixed number of queries."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        location = PlaceLocationFactory(education=t_education)
        for index in range(4):
            PlaceFactory(
                education=t_education,
                name=f"Member {index}",
                code=f"MEM{index}",
                parent=umbrella,
                location=location,
            )
        url = reverse("v1:education-place-list", args=[t_education.id])

        def count_queries() -> tuple[int, list]:
            with CaptureQueriesContext(connection) as queries:
                response = api_client.get(url)
                assert response.status_code == status.OK
                data = response.data
            return len(queries), data

        queries_for_four_members, _ = count_queries()

        for index in range(4, 8):
            PlaceFactory(
                education=t_education,
                name=f"Member {index}",
                code=f"MEM{index}",
                parent=umbrella,
                location=location,
            )

        queries_for_eight_members, places = count_queries()

        assert queries_for_eight_members == queries_for_four_members
        umbrella_data = next(place for place in places if place["id"] == umbrella.id)
        assert len(umbrella_data["children"]) == 8

    def test_place_list_does_not_query_the_contact_emails_per_contact(self, api_client, t_education):
        """Regression for METIS-BACKEND-8T: every contact used to cost an extra email query."""
        place = PlaceFactory(education=t_education)
        contacts = [ContactFactory(place=place) for _ in range(2)]
        url = reverse("v1:education-place-list", args=[t_education.id])

        def count_queries() -> tuple[int, dict]:
            with CaptureQueriesContext(connection) as queries:
                response = api_client.get(url)
                assert response.status_code == status.OK
            return len(queries), {row["id"]: row for row in response.data}

        count_queries()  # warm up the per-process content type cache
        queries_for_two_contacts, _ = count_queries()

        contacts += [ContactFactory(place=place) for _ in range(2)]
        queries_for_four_contacts, data = count_queries()

        assert queries_for_four_contacts == queries_for_two_contacts
        assert len(data[place.id]["contacts"]) == 4
        assert sorted(contact["email_addresses"][0]["email"] for contact in data[place.id]["contacts"]) == sorted(
            contact.user.email for contact in contacts
        )

    def test_set_umbrella_place(self, api_client, t_education, t_place):  # noqa: D102
        """A place of the same education may become a member place of an umbrella place."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        url = reverse("v1:education-place-detail", args=[t_education.id, t_place.id])
        response = api_client.patch(url, {"parent": umbrella.id})
        assert response.status_code == status.OK
        assert response.data["parent"] == umbrella.id

    def test_offered_place_cannot_become_an_umbrella(self, api_client, t_education, t_place):
        """A place that is offered to a project cannot be marked as an umbrella place."""
        url = reverse("v1:education-place-detail", args=[t_education.id, t_place.id])
        response = api_client.patch(url, {"is_umbrella": True})

        assert response.status_code == status.BAD_REQUEST
        t_place.refresh_from_db()
        assert t_place.is_umbrella is False

    def test_place_with_mentor_contacts_cannot_become_an_umbrella(self, api_client, t_education):
        """A place with mentors cannot become an umbrella place, as umbrella contacts do not mentor."""
        place = PlaceFactory(education=t_education)
        ContactFactory(place=place, is_admin=True, is_mentor=True)
        url = reverse("v1:education-place-detail", args=[t_education.id, place.id])

        response = api_client.patch(url, {"is_umbrella": True})

        assert response.status_code == status.BAD_REQUEST
        assert response.data == {
            "detail": "A place can only become an umbrella place when all its contacts are admins and no mentors."
        }
        place.refresh_from_db()
        assert place.is_umbrella is False

    def test_place_with_non_admin_contacts_cannot_become_an_umbrella(self, api_client, t_education):
        """A place with contacts that are no admins cannot become an umbrella place."""
        place = PlaceFactory(education=t_education)
        ContactFactory(place=place, is_admin=False, is_mentor=False)
        url = reverse("v1:education-place-detail", args=[t_education.id, place.id])

        response = api_client.patch(url, {"is_umbrella": True})

        assert response.status_code == status.BAD_REQUEST
        place.refresh_from_db()
        assert place.is_umbrella is False

    def test_place_with_umbrella_contacts_can_become_an_umbrella(self, api_client, t_education):
        """A place whose contacts already fit an umbrella can become one."""
        place = PlaceFactory(education=t_education)
        ContactFactory(place=place, is_admin=True, is_mentor=False)
        url = reverse("v1:education-place-detail", args=[t_education.id, place.id])

        response = api_client.patch(url, {"is_umbrella": True})

        assert response.status_code == status.OK
        assert response.data["is_umbrella"] is True

    def test_legacy_umbrella_with_non_admin_contacts_can_still_be_edited(self, api_client, t_education):
        """An existing umbrella with contacts that predate the rule stays editable."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        ContactFactory(place=umbrella, is_admin=False, is_mentor=False)
        url = reverse("v1:education-place-detail", args=[t_education.id, umbrella.id])

        response = api_client.patch(url, {"name": "Renamed umbrella"})

        assert response.status_code == status.OK
        assert response.data["name"] == "Renamed umbrella"

    def test_place_cannot_be_its_own_umbrella(self, api_client, t_education, t_place):
        """A place cannot be its own umbrella place."""
        url = reverse("v1:education-place-detail", args=[t_education.id, t_place.id])
        response = api_client.patch(url, {"parent": t_place.id})
        assert response.status_code == status.BAD_REQUEST

    def test_umbrella_cannot_have_an_umbrella(self, api_client, t_education, t_place):
        """A place cannot become a member place of a place that is a member place itself."""
        outer = PlaceFactory(education=t_education)
        inner = PlaceFactory(education=t_education, parent=outer)
        url = reverse("v1:education-place-detail", args=[t_education.id, t_place.id])
        response = api_client.patch(url, {"parent": inner.id})
        assert response.status_code == status.BAD_REQUEST

    def test_place_with_members_cannot_be_a_member(self, api_client, t_education, t_place):
        """A place with member places cannot become a member place itself."""
        PlaceFactory(education=t_education, parent=t_place)
        other = PlaceFactory(education=t_education)
        url = reverse("v1:education-place-detail", args=[t_education.id, t_place.id])
        response = api_client.patch(url, {"parent": other.id})
        assert response.status_code == status.BAD_REQUEST

    def test_create_umbrella_place(self, api_client, t_education):
        """A new place can be created as an umbrella place, before it has member places."""
        url = reverse("v1:education-place-list", args=[t_education.id])
        data = {"education_id": t_education.id, "name": "New umbrella", "code": "UMB-NEW", "is_umbrella": True}

        response = api_client.post(url, data)

        assert response.status_code == status.CREATED
        assert response.data["is_umbrella"] is True

    def test_place_with_members_cannot_lose_its_umbrella_flag(self, api_client, t_education):
        """A place with member places stays marked as an umbrella place."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        PlaceFactory(education=t_education, parent=umbrella)
        url = reverse("v1:education-place-detail", args=[t_education.id, umbrella.id])

        response = api_client.patch(url, {"is_umbrella": False})

        assert response.status_code == status.BAD_REQUEST
        umbrella.refresh_from_db()
        assert umbrella.is_umbrella is True

    def _members_url(self, education, umbrella):
        return reverse("v1:education-place-members", args=[education.id, umbrella.id])

    def test_link_and_unlink_member_places(self, api_client, t_education):
        """The office links and unlinks member places in one save."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        place = PlaceFactory(education=t_education)
        url = self._members_url(t_education, umbrella)

        response = api_client.post(url, {"add": [place.id], "remove": []})

        assert response.status_code == status.OK
        place.refresh_from_db()
        assert place.parent_id == umbrella.id
        assert place.id in [child["id"] for child in response.data["children"]]

        response = api_client.post(url, {"add": [], "remove": [place.id]})

        assert response.status_code == status.OK
        place.refresh_from_db()
        assert place.parent_id is None
        assert place.id not in [child["id"] for child in response.data["children"]]

    def test_member_place_of_another_education_is_refused(self, api_client, t_education, t_second_education):
        """A place of another education cannot join the umbrella."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        other = PlaceFactory(education=t_second_education)

        response = api_client.post(self._members_url(t_education, umbrella), {"add": [other.id]})

        assert response.status_code == status.BAD_REQUEST
        other.refresh_from_db()
        assert other.parent_id is None

    def test_umbrella_place_cannot_become_a_member_place(self, api_client, t_education):
        """An umbrella place cannot be nested under another umbrella place."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        other_umbrella = PlaceFactory(education=t_education, is_umbrella=True)

        response = api_client.post(self._members_url(t_education, umbrella), {"add": [other_umbrella.id]})

        assert response.status_code == status.BAD_REQUEST

    def test_a_place_with_a_parent_cannot_become_a_member_place(self, api_client, t_education):
        """A place already in an umbrella cannot join another one."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        other_umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        place = PlaceFactory(education=t_education, parent=other_umbrella)

        response = api_client.post(self._members_url(t_education, umbrella), {"add": [place.id]})

        assert response.status_code == status.BAD_REQUEST

    def test_a_non_umbrella_place_cannot_have_member_places(self, api_client, t_education, t_place):
        """Only an umbrella place manages member places."""
        response = api_client.post(self._members_url(t_education, t_place), {"add": []})

        assert response.status_code == status.BAD_REQUEST

    def test_umbrella_contact_cannot_become_a_mentor(self, api_client, t_education):
        """An umbrella place only carries admins, so its contacts cannot mentor."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        contact = ContactFactory(place=umbrella, is_admin=True, is_mentor=False)
        url = reverse("v1:education-place-contact-detail", args=[t_education.id, umbrella.id, contact.id])

        response = api_client.patch(url, {"is_mentor": True})

        assert response.status_code == status.BAD_REQUEST
        assert "detail" in response.data
        contact.refresh_from_db()
        assert contact.is_mentor is False

    def test_umbrella_contact_cannot_lose_admin(self, api_client, t_education):
        """An umbrella place only carries admins, so its contacts cannot be demoted."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        contact = ContactFactory(place=umbrella, is_admin=True, is_mentor=False)
        url = reverse("v1:education-place-contact-detail", args=[t_education.id, umbrella.id, contact.id])

        response = api_client.patch(url, {"is_admin": False})

        assert response.status_code == status.BAD_REQUEST
        assert response.data["detail"] == "A contact of an umbrella place must be an admin."
        contact.refresh_from_db()
        assert contact.is_admin is True

    def test_member_place_contact_can_still_become_a_mentor(self, api_client, t_education):
        """A member place keeps mentors."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        member = PlaceFactory(education=t_education, parent=umbrella)
        contact = ContactFactory(place=member, is_admin=False, is_mentor=False)
        url = reverse("v1:education-place-contact-detail", args=[t_education.id, member.id, contact.id])

        response = api_client.patch(url, {"is_mentor": True})

        assert response.status_code == status.OK
        contact.refresh_from_db()
        assert contact.is_mentor is True

    def test_a_failing_member_place_rolls_the_whole_save_back(self, api_client, t_education, t_second_education):
        """One refused place leaves no other place linked."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        place = PlaceFactory(education=t_education)
        other_education_place = PlaceFactory(education=t_second_education)

        response = api_client.post(
            self._members_url(t_education, umbrella),
            {"add": [place.id, other_education_place.id]},
        )

        assert response.status_code == status.BAD_REQUEST
        place.refresh_from_db()
        assert place.parent_id is None

    @pytest.mark.parametrize("data", [{"add": 5}, {"add": "11"}, {"add": [None]}, {"add": [0]}])
    def test_invalid_members_payload_is_refused(self, api_client, t_education, data):
        """Malformed place ids are refused without a 500."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)

        response = api_client.post(self._members_url(t_education, umbrella), data)

        assert response.status_code == status.BAD_REQUEST

    def test_a_place_cannot_be_added_and_removed_in_one_save(self, api_client, t_education):
        """The diff is unambiguous: a place is either added or removed."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        place = PlaceFactory(education=t_education)

        response = api_client.post(self._members_url(t_education, umbrella), {"add": [place.id], "remove": [place.id]})

        assert response.status_code == status.BAD_REQUEST
        place.refresh_from_db()
        assert place.parent_id is None


@pytest.mark.api
def test_update_info_sheet_drops_values_of_a_removed_option(api_client, place_admin):
    """A stored value of an option that was taken out of the place form is dropped, not refused."""
    form = get_audiology_place_form()
    timetable = form["fieldsets"][1]["fields"][0]
    timetable["options"] = [option for option in timetable["options"] if option["value"] != "N8"]

    education = EducationFactory(config=get_basic_education_config() | {"places": {"form": form}})
    place = PlaceFactory(education=education)
    ContactFactory(place=place, user=place_admin, is_admin=True)
    api_client.force_authenticate(user=place_admin)

    url = reverse("v1:education-place-info-sheet", args=[education.id, place.id])
    response = api_client.post(url, {"data": {"uurroster": ["maandag_VM", "donderdag_N8"]}}, format="json")

    assert response.status_code == status.OK
    assert place.info_sheets.get().data == {"uurroster": ["maandag_VM"]}
