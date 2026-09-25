from http import HTTPStatus as status

import pytest
from django.urls import reverse

from tests._factories import QuestioningFactory, StudentFactory


@pytest.fixture
def questioning(t_project):  # noqa: D103
    return QuestioningFactory(project=t_project, type="student_tops", period=t_project.periods.first())


@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "options": status.FORBIDDEN,
    }

    def test_get_options(self, api_client, t_project, questioning):  # noqa: D102
        url = reverse("v1:project-questioning-options", args=[t_project.education_id, t_project.id, questioning.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["options"]


class TestForAuthenticated(TestForAnonymous):
    """Tests for authenticated users."""

    expected_status_codes: dict[str, status] = {
        "options": status.OK,
    }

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

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_office_member)

    def test_render_email_with_project_student(self, api_client, t_project, questioning):  # noqa: D102
        student = StudentFactory(project=t_project)
        url = reverse(
            "v1:project-questioning-render-email", args=[t_project.education_id, t_project.id, questioning.id]
        )
        response = api_client.post(url, {"student_id": student.pk, "email_body": "{{ student.user.email }}"})
        assert response.status_code == status.OK
        assert response.data["rendered_body"] == student.user.email

    def test_render_email_rejects_student_from_other_project(self, api_client, t_project, questioning):  # noqa: D102
        other_student = StudentFactory()
        url = reverse(
            "v1:project-questioning-render-email", args=[t_project.education_id, t_project.id, questioning.id]
        )
        response = api_client.post(url, {"student_id": other_student.pk, "email_body": "{{ student.user.email }}"})
        assert response.status_code == status.FORBIDDEN

    def test_patch_questioning_form_definition(self, api_client, t_project, questioning):
        """Test that PATCH request with form_definition works correctly.

        This test specifically addresses a bug where partial updates (PATCH) would fail
        validation because the validate() method was creating a new model instance with
        only the fields from validated_data, missing required fields like 'type' needed
        for proper form_definition validation.
        """
        url = reverse("v1:project-questioning-detail", args=[t_project.education_id, t_project.id, questioning.id])

        # Update form_definition with new num_tops value
        new_form_definition = {
            "type": "project_places",
            "num_tops": 5,
            "title": {"nl": "Test", "en": "Test"},
        }

        response = api_client.patch(url, {"form_definition": new_form_definition})
        assert response.status_code == status.OK
        assert response.data["form_definition"]["num_tops"] == 5

    def test_patch_questioning_without_type_in_payload(self, api_client, t_project, questioning):
        """Test that PATCH request works when 'type' is not in the payload.

        This verifies that the fix properly merges existing instance data with
        validated_data, so that validation has access to all required fields.
        """
        url = reverse("v1:project-questioning-detail", args=[t_project.education_id, t_project.id, questioning.id])

        # Only update form_definition, without including 'type' in the payload
        # The validate() method should get 'type' from the existing instance
        new_form_definition = {
            "type": "project_places",
            "num_tops": 7,
        }

        response = api_client.patch(url, {"form_definition": new_form_definition})
        assert response.status_code == status.OK
        assert response.data["form_definition"]["num_tops"] == 7
        # Verify type is still the original value
        assert response.data["type"] == "student_tops"
