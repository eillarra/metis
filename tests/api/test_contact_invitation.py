from http import HTTPStatus as status

import pytest
from django.urls import reverse

from metis.models import Contact
from tests._factories import ContactFactory, PlaceFactory


@pytest.mark.api
@pytest.mark.django_db
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "place_invite": status.FORBIDDEN,
        "existing_contact_invite": status.FORBIDDEN,
    }

    def _get_contact_invite_data(self, place, project_id=None):
        return {}

    def test_invite_contact(self, api_client, t_education, t_place):  # noqa: D102
        url = reverse("v1:education-place-invite", args=[t_education.id, t_place.id])
        data = self._get_contact_invite_data(t_place)
        response = api_client.post(url, data)
        assert response.status_code == self.expected_status_codes["place_invite"]

    def test_invite_contact_from_project(self, api_client, t_project, t_place):  # noqa: D102
        url = reverse("v1:education-place-invite", args=[t_project.education.id, t_place.id])
        data = self._get_contact_invite_data(t_place, t_project.id)
        response = api_client.post(url, data)
        assert response.status_code == self.expected_status_codes["place_invite"]

    def test_invite_existing_contact(self, api_client, t_education, t_place):  # noqa: D102
        contact = t_place.contacts.first()
        url = reverse("v1:education-place-contact-invite", args=[t_education.id, t_place.id, contact.id])
        response = api_client.post(url)
        assert response.status_code == self.expected_status_codes["existing_contact_invite"]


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


class TestForOfficeMember(TestForAuthenticated):
    """Tests for an office member in t_education."""

    expected_status_codes = {
        "place_invite": status.CREATED,
        "existing_contact_invite": status.NO_CONTENT,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_office_member)

    def _get_contact_invite_data(self, place, project_id=None):  # noqa: D102
        return {
            "project_id": project_id,
            "name": "Test Contact",
            "emails": ["contact@uzgent.be"],
            "data": {
                "is_mentor": False,
            },
        }

    @pytest.mark.parametrize(
        "data",
        [
            {"name": "Test Contact"},
            {
                "name": "Test Contact",
                "emails": ["contact@uzgent"],
                "data": {
                    "is_mentor": False,
                },
            },
            {
                "name": "Test Contact",
                "emails": ["contact@uzgent.be; anotheremail@uzgent.be"],
                "data": {
                    "is_mentor": False,
                },
            },
            {
                "name": "Test Contact",
                "emails": ["contact@uzgent.be"],
                "data": "is_admin",
            },
            {
                "name": "Test Contact",
                "emails": ["contact@uzgent.be"],
                "data": {"is_admin": "yes"},
            },
        ],
    )
    def test_invite_contact_bad_request(self, api_client, t_education, t_place, data):  # noqa: D102
        url = reverse("v1:education-place-invite", args=[t_education.id, t_place.id])
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.BAD_REQUEST

    def test_invite_contact_only_accepts_the_contact_flags(
        self, api_client, t_education, t_place, t_office_member, t_random_user
    ):
        """The invite payload cannot override other contact fields, such as created_by."""
        url = reverse("v1:education-place-invite", args=[t_education.id, t_place.id])
        data = {
            "name": "Test Contact",
            "emails": ["new.contact@uzgent.be"],
            "data": {"is_admin": True, "created_by": t_random_user.id},
        }

        response = api_client.post(url, data, format="json")

        assert response.status_code == status.CREATED
        contact = Contact.objects.get(id=response.data["id"])
        assert contact.is_admin is True
        assert contact.created_by == t_office_member

    def test_invite_contact_from_wrong_project(self, api_client, t_education, t_place):  # noqa: D102
        url = reverse("v1:education-place-invite", args=[t_education.id, t_place.id])
        data = self._get_contact_invite_data(t_place, 99999)  # this is like project None for welcome email tagging
        response = api_client.post(url, data)
        assert response.status_code == self.expected_status_codes["place_invite"]

    def test_invite_contact_twice_is_idempotent(self, api_client, t_education, t_place):  # noqa: D102
        """Regression METIS-BACKEND-7J: re-inviting the same contact must not 500 on the unique constraint."""
        url = reverse("v1:education-place-invite", args=[t_education.id, t_place.id])
        data = self._get_contact_invite_data(t_place)

        first = api_client.post(url, data)
        second = api_client.post(url, data)

        assert first.status_code == status.CREATED
        assert second.status_code == status.CREATED
        assert Contact.objects.filter(place=t_place, user__email="contact@uzgent.be").count() == 1

    def test_invite_contact_to_umbrella_place_is_always_an_admin_without_mentor(self, api_client, t_education):
        """An invitation to an umbrella place ignores the flags and creates an admin contact."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        url = reverse("v1:education-place-invite", args=[t_education.id, umbrella.id])
        data = {
            "name": "Umbrella Contact",
            "emails": ["umbrella@example.com"],
            "data": {"is_admin": False, "is_mentor": True},
        }

        response = api_client.post(url, data)

        assert response.status_code == status.CREATED
        contact = Contact.objects.get(place=umbrella, user__email="umbrella@example.com")
        assert contact.is_admin is True
        assert contact.is_mentor is False

    def test_reinviting_an_umbrella_mentor_makes_them_an_admin(self, api_client, t_education):
        """Re-inviting an existing mentor of an umbrella place promotes them and drops the mentor right."""
        umbrella = PlaceFactory(education=t_education, is_umbrella=True)
        contact = ContactFactory(place=umbrella, is_admin=False, is_mentor=True)
        url = reverse("v1:education-place-invite", args=[t_education.id, umbrella.id])

        response = api_client.post(url, {"name": "Umbrella Mentor", "emails": [contact.user.email]})

        assert response.status_code == status.CREATED
        contact.refresh_from_db()
        assert contact.is_admin is True
        assert contact.is_mentor is False
        assert umbrella.contacts.count() == 1
