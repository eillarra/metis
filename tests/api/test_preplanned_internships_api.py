"""Tests for the stageplaats (preplanned internships) API bug fixes.

Covers three bugs:
1. Cross-education data leak: the API returned internships from all educations.
2. search_places used the wrong education (derived from an arbitrary first internship).
3. Inconsistent error responses: scenario 3 returned ``{"error": "..."}`` instead of
   raising ``ValidationError`` (``{"detail": "..."}``).
"""

from http import HTTPStatus as status

import pytest
from django.urls import reverse

from metis.models import Internship, User
from tests._factories import (
    EducationFactory,
    FacultyFactory,
    InternshipFactory,
    PeriodFactory,
    PlaceFactory,
    ProgramBlockFactory,
    ProgramFactory,
    ProgramInternshipFactory,
    ProjectFactory,
    StudentFactory,
)


@pytest.fixture
def second_education(db):
    """Create a second education with a project, program, block, internship, and period."""
    faculty = FacultyFactory.create()
    education = EducationFactory.create(faculty=faculty, code="second")
    program = ProgramFactory.create(education=education)
    block = ProgramBlockFactory.create(program=program)
    program_internship = ProgramInternshipFactory.create(block=block)
    project = ProjectFactory.create(education=education, program=program)
    PeriodFactory.create(project=project, program_internship=program_internship)
    return education, project


@pytest.fixture
def student_with_two_educations(db, t_project, second_education):
    """Create a student with preplanning internships in two different educations."""
    student = StudentFactory.create(project=t_project)
    period = t_project.periods.first()
    discipline = period.program_internship.get_available_disciplines().first()

    # Internship in the first education (t_project.education, code="audio")
    internship1 = InternshipFactory.create(
        project=t_project,
        period=period,
        project_place=None,
        status=Internship.PREPLANNING,
        student=student,
        discipline=discipline,
    )

    # Internship in the second education
    second_edu, second_project = second_education
    second_student = StudentFactory.create(project=second_project, user=student.user)
    second_period = second_project.periods.first()
    second_discipline = second_period.program_internship.get_available_disciplines().first()
    internship2 = InternshipFactory.create(
        project=second_project,
        period=second_period,
        project_place=None,
        status=Internship.PREPLANNING,
        student=second_student,
        discipline=second_discipline,
    )

    return student, internship1, internship2


@pytest.mark.api
class TestEducationFiltering:
    """Bug fix 1: the API must filter internships by the ``education`` query parameter."""

    def test_list_without_education_returns_all(self, api_client, student_with_two_educations):
        """Without the education param, all preplanning internships are returned (backward compatible)."""
        student, internship1, internship2 = student_with_two_educations
        api_client.force_authenticate(user=student.user)

        url = reverse("v1:student-preplanned-internship-list")
        response = api_client.get(url)

        assert response.status_code == status.OK
        ids = {item["id"] for item in response.data}
        assert internship1.id in ids
        assert internship2.id in ids

    def test_list_with_education_filters_correctly(self, api_client, student_with_two_educations):
        """With the education param, only internships for that education are returned."""
        student, internship1, internship2 = student_with_two_educations
        api_client.force_authenticate(user=student.user)

        url = reverse("v1:student-preplanned-internship-list")
        response = api_client.get(url, {"education": "audio"})

        assert response.status_code == status.OK
        ids = {item["id"] for item in response.data}
        assert internship1.id in ids
        assert internship2.id not in ids

    def test_list_with_second_education_filters_correctly(self, api_client, student_with_two_educations):
        """With the second education param, only internships for the second education are returned."""
        student, internship1, internship2 = student_with_two_educations
        api_client.force_authenticate(user=student.user)

        url = reverse("v1:student-preplanned-internship-list")
        response = api_client.get(url, {"education": "second"})

        assert response.status_code == status.OK
        ids = {item["id"] for item in response.data}
        assert internship2.id in ids
        assert internship1.id not in ids


@pytest.mark.api
class TestInvalidPhoneNumber:
    """Bug fix 4: an invalid phone number returns a DRF 400, not a 500."""

    def test_scenario3_invalid_phone_returns_bad_request(self, api_client, student_with_two_educations):
        """A malformed phone number in scenario 3 returns a clean 400 error."""
        student, internship1, _ = student_with_two_educations
        api_client.force_authenticate(user=student.user)

        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship1.id,
            "place_name": "Test Place",
            "place_address": "Test Address",
            "place_contact_name": "Test Mentor",
            "place_contact_email": "mentor@example.com",
            "place_contact_phone_number": "not-a-phone",
        }

        response = api_client.post(url, data, format="json")

        assert response.status_code == status.BAD_REQUEST
        assert "error" not in response.data
        assert "phone" in str(response.data).lower()

    def test_scenario2_invalid_mentor_email_returns_bad_request(self, api_client, student_with_two_educations):
        """Regression METIS-BACKEND-8K: a malformed mentor email returns a 400 and creates no user."""
        student, internship1, _ = student_with_two_educations
        api_client.force_authenticate(user=student.user)

        place = PlaceFactory.create(education=internship1.project.education)
        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship1.id,
            "place_id": place.id,
            "place_contact_name": "Test Mentor",
            "place_contact_email": "laure.decreton@ugent.be>",
        }

        response = api_client.post(url, data, format="json")

        assert response.status_code == status.BAD_REQUEST
        assert not User.objects.filter(email="laure.decreton@ugent.be>").exists()


@pytest.mark.api
class TestSearchPlacesEducation:
    """Bug fix 2: search_places must use the ``education`` query parameter."""

    def test_search_places_uses_education_param(self, api_client, student_with_two_educations):
        """search_places returns results for the specified education, not an arbitrary one."""
        student, internship1, internship2 = student_with_two_educations
        api_client.force_authenticate(user=student.user)

        # Create a place in the second education only
        second_education_obj = internship2.project.education
        PlaceFactory.create(education=second_education_obj, name="UniqueSecondEduPlace")

        url = reverse("v1:student-preplanned-internship-search-places")
        response = api_client.get(url, {"q": "UniqueSecondEdu", "education": "second"})

        assert response.status_code == status.OK
        names = [r.get("name", "") for r in response.data["results"]]
        assert any("UniqueSecondEdu" in n for n in names)

    def test_search_places_without_education_falls_back(self, api_client, student_with_two_educations):
        """Without the education param, search_places falls back to the first internship's education."""
        student, internship1, internship2 = student_with_two_educations
        api_client.force_authenticate(user=student.user)

        url = reverse("v1:student-preplanned-internship-search-places")
        response = api_client.get(url, {"q": "test"})

        assert response.status_code == status.OK
        assert "results" in response.data


@pytest.mark.api
class TestErrorResponseConsistency:
    """Bug fix 3: all error responses must use ``ValidationError`` (``{"detail": "..."}``)."""

    def test_scenario3_missing_field_returns_detail(self, api_client, student_with_two_educations):
        """Scenario 3 with a missing field returns a DRF error, not ``{"error": "..."}``."""
        student, internship1, _ = student_with_two_educations
        api_client.force_authenticate(user=student.user)

        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship1.id,
            # Missing all required scenario-3 fields
        }

        response = api_client.post(url, data, format="json")
        assert response.status_code == status.BAD_REQUEST
        # The response should use DRF's standard error format, not {"error": "..."}
        assert "error" not in response.data
        assert "place_name" in str(response.data)

    def test_scenario3_empty_email_returns_detail(self, api_client, student_with_two_educations):
        """Scenario 3 with an empty email returns a DRF error, not ``{"error": "..."}``."""
        student, internship1, _ = student_with_two_educations
        api_client.force_authenticate(user=student.user)

        url = reverse("v1:student-preplanned-internship-list")
        data = {
            "internship_id": internship1.id,
            "place_name": "Test Place",
            "place_address": "Test Address",
            "place_contact_name": "Test Mentor",
            "place_contact_email": "",
            "place_contact_phone_number": "+32 123456789",
        }

        response = api_client.post(url, data, format="json")
        assert response.status_code == status.BAD_REQUEST
        assert "error" not in response.data
        assert "email" in str(response.data).lower()
