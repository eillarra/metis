from http import HTTPStatus as status

import pytest
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse

from metis.models.rel.phone_numbers import PhoneNumber
from tests._factories import ContactFactory


@pytest.fixture
def admin_contact(db, t_place):  # noqa: D103
    return ContactFactory(place=t_place, is_admin=True)


@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "phone_number_list": status.FORBIDDEN,
        "phone_number_detail": status.FORBIDDEN,
        "phone_number_create": status.FORBIDDEN,
        "phone_number_update": status.FORBIDDEN,
        "phone_number_delete": status.FORBIDDEN,
    }

    def _create_phone_number(self, place):
        return PhoneNumber.objects.create(content_object=place, **self._get_phone_number_data())

    def _get_phone_number_data(self):
        return {
            "type": "mobile",
            "number": "+32 123456789",
        }

    def test_list_phone_numbers(self, api_client, t_place):  # noqa: D102
        ct = ContentType.objects.get_for_model(t_place)
        url = reverse("v1:phone-number-list", args=[ct.id, t_place.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["phone_number_list"]

    def test_create_phone_number_place(self, api_client, t_place):  # noqa: D102
        ct = ContentType.objects.get_for_model(t_place)
        url = reverse("v1:phone-number-list", args=[ct.id, t_place.id])
        data = self._get_phone_number_data()
        response = api_client.post(url, data)
        assert response.status_code == self.expected_status_codes["phone_number_create"]

        if response.status_code == status.CREATED:
            assert response.data["number"] == data["number"]
            assert t_place.phone_numbers.count() == 1

    def test_update_phone_number_place(self, api_client, t_place):  # noqa: D102
        phone_number = self._create_phone_number(t_place)
        ct = ContentType.objects.get_for_model(t_place)
        url = reverse("v1:phone-number-detail", args=[ct.id, t_place.id, phone_number.pk])
        data = self._get_phone_number_data()
        response = api_client.put(url, data)
        assert response.status_code == self.expected_status_codes["phone_number_update"]

    def test_partial_update_phone_number_place(self, api_client, t_place):  # noqa: D102
        phone_number = self._create_phone_number(t_place)
        ct = ContentType.objects.get_for_model(t_place)
        url = reverse("v1:phone-number-detail", args=[ct.id, t_place.id, phone_number.pk])
        response = api_client.patch(url, {"number": "123 45 67 89"})
        assert response.status_code == self.expected_status_codes["phone_number_update"]

    def test_delete_phone_number_place(self, api_client, t_place):  # noqa: D102
        phone_number = self._create_phone_number(t_place)
        ct = ContentType.objects.get_for_model(t_place)
        url = reverse("v1:phone-number-detail", args=[ct.id, t_place.id, phone_number.pk])
        response = api_client.delete(url)
        assert response.status_code == self.expected_status_codes["phone_number_delete"]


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
    """Tests for an office member in t_education.

    Office members can add phone numbers to places, places, project_places, students, contacts...
    - users can only uopdate or delete their own phone numbers.
    """

    created_by = None
    expected_status_codes = {
        "phone_number_list": status.OK,
        "phone_number_detail": status.OK,
        "phone_number_create": status.CREATED,
        "phone_number_update": status.OK,
        "phone_number_delete": status.NO_CONTENT,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        self.created_by = t_office_member
        api_client.force_authenticate(user=t_office_member)

    def test_create_phone_number_invalid_number_returns_bad_request(self, api_client, t_place):  # noqa: D102
        """Regression METIS-BACKEND-8N: an unparseable number returns a clean 400, not a 500."""
        ct = ContentType.objects.get_for_model(t_place)
        url = reverse("v1:phone-number-list", args=[ct.id, t_place.id])
        data = self._get_phone_number_data()
        data["number"] = "not-a-phone"

        response = api_client.post(url, data)

        assert response.status_code == status.BAD_REQUEST
        assert "phone" in str(response.data).lower()


class TestForOfficeMemberTwo(TestForOfficeMember):
    """Tests for a second office member in t_education."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member, t_second_office_member):  # noqa: D102
        self.created_by = t_office_member
        api_client.force_authenticate(user=t_second_office_member)


class TestForAdminContact(TestForOfficeMember):
    """Tests for an admin contact in t_place."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, admin_contact):  # noqa: D102
        self.created_by = admin_contact.user
        api_client.force_authenticate(user=admin_contact.user)
