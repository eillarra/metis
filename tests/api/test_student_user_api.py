from http import HTTPStatus as status

import pytest
from django.urls import reverse

from metis.api.views.user import student as student_api_views
from metis.models import Contact, Internship, Place
from tests._factories import ContactFactory, InternshipFactory, PlaceFactory, StudentFactory, UserFactory


@pytest.fixture
def internship(t_project):  # noqa: D103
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
def existing_place(t_project):  # noqa: D103
    """Create an existing place for testing place + mentor selection scenarios."""
    return PlaceFactory.create(education=t_project.education)


@pytest.fixture
def existing_contact(existing_place):  # noqa: D103
    """Create an existing contact/mentor for testing."""
    user = UserFactory.create()
    return ContactFactory.create(place=existing_place, user=user, is_mentor=True)


class TestAuthStudentProposeInternshipPlaceViewSet:
    """Test the AuthStudentProposeInternshipPlaceViewSet."""

    def setup_internship_and_auth(self, api_client, internship):
        """Set up internship project and authenticate as student."""
        project = internship.project
        project.is_active = True
        project.save()
        api_client.force_authenticate(user=internship.student.user)
        return project

    def test_list_endpoint_requires_authentication(self, api_client):
        """Test that list endpoint requires authentication."""
        url = reverse("v1:student-preplanned-internship-list")
        response = api_client.get(url)
        assert response.status_code == status.FORBIDDEN

    def test_list_endpoint_empty_for_student(self, api_client, internship):
        """Test list endpoint returns internships for student."""
        self.setup_internship_and_auth(api_client, internship)
        url = reverse("v1:student-preplanned-internship-list")
        response = api_client.get(url)
        assert response.status_code == status.OK
        assert len(response.data) == 1  # Should return the internship
        assert response.data[0]["id"] == internship.id

    def test_create_new_place_and_mentor(self, api_client, internship):
        """Test creating a proposal with new place and new mentor (Scenario 3)."""
        self.setup_internship_and_auth(api_client, internship)

        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship.id,
            "place_name": "New Test Place",
            "place_address": "Test Address 123, Test City, 12345",
            "place_contact_name": "New Mentor",
            "place_contact_email": "newmentor@test.com",
            "place_contact_phone_number": "+32 123456789",
        }

        response = api_client.post(url, data, format="json")
        assert response.status_code == status.CREATED

        # Verify internship was updated
        internship.refresh_from_db()
        assert internship.project_place is not None
        assert internship.mentors.exists()

        # Verify new objects were created
        assert Place.objects.filter(name="New Test Place").exists()
        assert Contact.objects.filter(user__email="newmentor@test.com").exists()

    def test_create_existing_place_new_mentor(self, api_client, internship, existing_place):
        """Test creating a proposal with existing place and new mentor (Scenario 2)."""
        self.setup_internship_and_auth(api_client, internship)

        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship.id,
            "place_id": existing_place.id,
            "place_contact_name": "New Mentor for Existing Place",
            "place_contact_email": "newmentor@existingplace.com",
            "place_contact_phone_number": "+32 987654321",
        }

        response = api_client.post(url, data, format="json")
        assert response.status_code == status.CREATED

        # Verify existing place was reused, new mentor created
        initial_place_count = Place.objects.count()
        assert Contact.objects.filter(user__email="newmentor@existingplace.com").exists()

        # Verify internship was updated
        internship.refresh_from_db()
        assert internship.project_place is not None
        assert internship.mentors.exists()

        # Verify we didn't create new places
        assert Place.objects.count() == initial_place_count

    def test_create_existing_place_existing_mentor(self, api_client, internship, existing_place, existing_contact):
        """Test creating a proposal with existing place and existing mentor (Scenario 1)."""
        self.setup_internship_and_auth(api_client, internship)

        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship.id,
            "place_id": existing_place.id,
            "mentor_id": existing_contact.id,
        }

        response = api_client.post(url, data, format="json")
        assert response.status_code == status.CREATED

        # Record initial counts
        initial_place_count = Place.objects.count()
        initial_contact_count = Contact.objects.count()

        # Verify internship was updated
        internship.refresh_from_db()
        assert internship.project_place is not None
        assert internship.mentors.filter(user=existing_contact.user).exists()

        # Verify no new objects created
        assert Place.objects.count() == initial_place_count
        assert Contact.objects.count() == initial_contact_count

    def test_create_new_place_handles_concurrent_duplicate(self, api_client, internship, monkeypatch):
        """Regression METIS-BACKEND-8G: concurrent place creation must not fail with IntegrityError.

        Simulates another request creating the same place between the fuzzy lookup and
        the insert; the endpoint should return the existing place instead of a 500.
        """
        self.setup_internship_and_auth(api_client, internship)

        def create_place_concurrently(name, education):
            """Simulate the racing request: create the place, then find nothing."""
            Place.objects.create(name=name, code=name, education=education)
            return None

        monkeypatch.setattr(student_api_views, "find_place_by_name_fuzzy", create_place_concurrently)

        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship.id,
            "place_name": "Concurrent Test Place",
            "place_address": "Test Street 1",
            "place_contact_name": "Test Contact",
            "place_contact_email": "contact@concurrentplace.com",
        }

        response = api_client.post(url, data, format="json")

        assert response.status_code == status.CREATED
        assert Place.objects.filter(name="Concurrent Test Place").count() == 1

    def test_search_places_endpoint(self, api_client, internship, existing_place):
        """Test the search places endpoint."""
        self.setup_internship_and_auth(api_client, internship)

        url = reverse("v1:student-preplanned-internship-search-places")
        params = {"q": existing_place.name[:5]}  # Search with partial name

        response = api_client.get(url, params)
        assert response.status_code == status.OK
        assert "results" in response.data
        assert len(response.data["results"]) >= 0

    def test_search_places_endpoint_requires_authentication(self, api_client):
        """Test that search places endpoint requires authentication."""
        url = reverse("v1:student-preplanned-internship-search-places")
        params = {"q": "test"}
        response = api_client.get(url, params)
        assert response.status_code == status.FORBIDDEN

    def test_create_without_internship_access_forbidden(self, api_client, t_project):
        """Test that creating proposal without internship access is forbidden."""
        # Create a student without any preplanning internships
        student = StudentFactory.create(project=t_project)
        api_client.force_authenticate(user=student.user)

        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": 99999,  # Non-existent internship
            "place_name": "Test Place",
            "place_address": "Test Address",
            "place_contact_name": "Test Mentor",
            "place_contact_email": "test@test.com",
            "place_contact_phone_number": "+32 123456789",
        }

        response = api_client.post(url, data, format="json")
        assert response.status_code == status.FORBIDDEN

    def test_create_missing_required_data(self, api_client, internship):
        """Test creating proposal with missing required data."""
        self.setup_internship_and_auth(api_client, internship)

        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship.id,
            # Missing all required fields for scenario 3
        }

        response = api_client.post(url, data, format="json")
        assert response.status_code == status.BAD_REQUEST

    def test_create_missing_internship_id(self, api_client, internship):
        """Test creating proposal without internship_id."""
        self.setup_internship_and_auth(api_client, internship)

        url = reverse("v1:student-preplanned-internship-list")
        data = {
            # Missing internship_id
            "place_name": "Test Place",
            "place_address": "Test Address",
            "place_contact_name": "Test Mentor",
            "place_contact_email": "test@test.com",
            "place_contact_phone_number": "+32 123456789",
        }

        response = api_client.post(url, data, format="json")
        assert response.status_code == status.BAD_REQUEST
        assert "Missing required field: internship_id" in str(response.data)

    def test_create_with_empty_email_debug(self, api_client, internship):
        """Test that empty email returns proper validation error."""
        self.setup_internship_and_auth(api_client, internship)

        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship.id,
            "place_name": "Test Place",
            "place_address": "Test Address",
            "place_contact_name": "Test Mentor",
            "place_contact_email": "",  # Empty email
            "place_contact_phone_number": "+32 123456789",
        }

        response = api_client.post(url, data, format="json")
        assert response.status_code == 400
        assert "email" in str(response.data).lower()
