from http import HTTPStatus as status

import pytest
from django.urls import reverse

from metis.models import Internship
from metis.utils.factories import ContactFactory, InternshipFactory, PlaceFactory, StudentFactory, UserFactory


@pytest.fixture
def internship(db, t_project):  # noqa: D103
    student = StudentFactory.create(project=t_project)
    period = t_project.periods.first()
    available_disciplines = period.program_internship.get_available_disciplines()
    internship = InternshipFactory.create(
        project=t_project,
        period=period,
        project_place=None,
        status=Internship.PREPLANNING,
        student=student,
        discipline=available_disciplines.first(),
    )
    return internship


@pytest.fixture
def internship2(db, t_project):  # noqa: D103
    student = StudentFactory.create(project=t_project)
    period = t_project.periods.first()
    available_disciplines = period.program_internship.get_available_disciplines()
    internship = InternshipFactory.create(
        project=t_project,
        period=period,
        project_place=None,
        status=Internship.PREPLANNING,
        student=student,
        discipline=available_disciplines.first(),
    )
    return internship


@pytest.fixture
def other_student(db, t_project):  # noqa: D103
    student = StudentFactory.create(project=t_project)
    return student.user


@pytest.fixture
def existing_place(db, t_project):  # noqa: D103
    """Create an existing place for testing place + mentor selection scenarios."""
    return PlaceFactory.create(education=t_project.education)


@pytest.fixture
def existing_contact(db, existing_place):  # noqa: D103
    """Create an existing contact/mentor for testing."""
    user = UserFactory.create()
    return ContactFactory.create(place=existing_place, user=user, is_mentor=True)


@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "preplanned_internship_list": status.FORBIDDEN,
        "preplanned_internship_create": status.FORBIDDEN,
        "preplanned_internship_create_invalid": status.FORBIDDEN,
    }

    def _get_propose_data(self, internship):
        return {
            "internship_id": internship.id,
            "place_name": "Test place",
            "place_address": "Test address",
            "place_contact_name": "Test contact",
            "place_contact_email": "contact@place.com",
            "place_contact_phone_number": "+32 123456789",
        }

    def _get_invalid_data(self, internship):
        return {
            "internship_id": internship.id,
            "place_contact_name": "Test contact",
            "place_contact_email": "contact@place.com",
        }

    def test_preplanned_internship_list(self, api_client):
        """Test proposing an internship place."""
        url = reverse("v1:student-preplanned-internship-list")
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["preplanned_internship_list"]

    def test_preplanned_internship_create(self, api_client, internship):
        """Test proposing an internship place."""
        url = reverse("v1:student-preplanned-internship-list")
        data = self._get_propose_data(internship)
        response = api_client.post(url, data)
        assert response.status_code == self.expected_status_codes["preplanned_internship_create"]

        if response.status_code == status.CREATED:
            internship.refresh_from_db()
            mentor = internship.mentors.first()
            assert mentor.user.email in data["place_contact_email"]
            assert internship.place.phone_numbers.first().number in data["place_contact_phone_number"]

    def test_preplanned_internship_create_invalid(self, api_client, internship):
        """Test proposing an internship place."""
        url = reverse("v1:student-preplanned-internship-list")
        response = api_client.post(url, self._get_invalid_data(internship))
        assert response.status_code == self.expected_status_codes["preplanned_internship_create_invalid"]


class TestForAuthenticated(TestForAnonymous):
    """Tests for authenticated users."""

    expected_status_codes: dict[str, status] = {
        "preplanned_internship_list": status.OK,
        "preplanned_internship_create": status.FORBIDDEN,
        "preplanned_internship_create_invalid": status.FORBIDDEN,  # Changed from BAD_REQUEST to FORBIDDEN
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_random_user):
        """Log in as user."""
        api_client.force_authenticate(user=t_random_user)


class TestForStudent(TestForAuthenticated):
    """Tests for internship mentors."""

    expected_status_codes = {
        "preplanned_internship_list": status.OK,
        "preplanned_internship_create": status.CREATED,
        "preplanned_internship_create_invalid": status.BAD_REQUEST,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, internship):
        """Log in as student."""
        api_client.force_authenticate(user=internship.student.user)

    def test_preplanned_internship_create_existing_place_existing_mentor(
        self, api_client, internship, existing_place, existing_contact
    ):
        """Test creating internship with existing place and existing mentor."""
        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship.id,
            "place_id": existing_place.id,
            "mentor_id": existing_contact.id,
        }
        response = api_client.post(url, data)
        assert response.status_code == status.CREATED

        internship.refresh_from_db()
        assert internship.project_place is not None
        assert internship.project_place.place == existing_place
        assert internship.mentors.filter(user=existing_contact.user).exists()

    def test_preplanned_internship_create_existing_place_new_mentor(self, api_client, internship, existing_place):
        """Test creating internship with existing place and new mentor contact."""
        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship.id,
            "place_id": existing_place.id,
            "place_contact_name": "New Mentor",
            "place_contact_email": "newmentor@place.com",
            "place_contact_phone_number": "+32 987654321",
        }
        response = api_client.post(url, data)
        assert response.status_code == status.CREATED

        internship.refresh_from_db()
        assert internship.project_place is not None
        assert internship.project_place.place == existing_place
        assert internship.mentors.filter(user__email="newmentor@place.com").exists()
        assert existing_place.contacts.filter(user__email="newmentor@place.com").exists()
        assert existing_place.phone_numbers.filter(number="+32 987654321").exists()

    def test_preplanned_internship_create_existing_place_invalid_mentor(self, api_client, internship, existing_place):
        """Test error when trying to use non-existent mentor with existing place."""
        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship.id,
            "place_id": existing_place.id,
            "mentor_id": 99999,  # Non-existent mentor ID
        }
        response = api_client.post(url, data)
        assert response.status_code == status.BAD_REQUEST
        assert "Invalid place or mentor selection" in str(response.data)

    def test_preplanned_internship_create_invalid_place(self, api_client, internship, existing_contact):
        """Test error when trying to use non-existent place."""
        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship.id,
            "place_id": 99999,  # Non-existent place ID
            "mentor_id": existing_contact.id,
        }
        response = api_client.post(url, data)
        assert response.status_code == status.BAD_REQUEST
        assert "Invalid place or mentor selection" in str(response.data)

    def test_preplanned_internship_create_missing_mentor_data(self, api_client, internship, existing_place):
        """Test error when providing place_id but missing mentor contact data."""
        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship.id,
            "place_id": existing_place.id,
            # Missing place_contact_name and place_contact_email
        }
        response = api_client.post(url, data)
        assert response.status_code == status.BAD_REQUEST
        assert "Missing mentor contact data" in str(response.data)

    def test_search_places_endpoint(self, api_client, internship, existing_place):
        """Test the search places endpoint."""
        url = reverse("v1:student-preplanned-internship-search-places")

        # Test search with query
        response = api_client.get(url, {"q": existing_place.name[:5]})
        assert response.status_code == status.OK
        assert "results" in response.data

        # Test search with short query (should return empty)
        response = api_client.get(url, {"q": "a"})  # Too short
        assert response.status_code == status.OK
        assert response.data["results"] == []

        # Test search with no query
        response = api_client.get(url)
        assert response.status_code == status.OK
        assert response.data["results"] == []

    def test_search_places_endpoint_no_internships(self, api_client):
        """Test search places endpoint when user has no internships."""
        url = reverse("v1:student-preplanned-internship-search-places")
        response = api_client.get(url, {"q": "test"})
        assert response.status_code == status.OK
        assert response.data["results"] == []


class TestForOtherStudent(TestForAuthenticated):
    """Tests for other students trying to access internships that don't belong to them."""

    expected_status_codes = {
        "preplanned_internship_list": status.OK,
        "preplanned_internship_create": status.FORBIDDEN,
        "preplanned_internship_create_invalid": status.FORBIDDEN,  # Added explicit expectation
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, internship2):
        """Log in as another student."""
        api_client.force_authenticate(user=internship2.student.user)
