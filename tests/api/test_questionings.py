from http import HTTPStatus as status

import pytest
from django.urls import reverse

from metis.utils.factories import QuestioningFactory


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
