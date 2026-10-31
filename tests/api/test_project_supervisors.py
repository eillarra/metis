from http import HTTPStatus as status

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from metis.models import User
from tests._factories import ProjectSupervisorFactory, UserFactory


@pytest.fixture
def supervisor(db, t_project):
    """Return a supervisor for the given project."""
    return ProjectSupervisorFactory.create(project=t_project)


@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "supervisor_list": status.FORBIDDEN,
        "supervisor_create": status.FORBIDDEN,
        "supervisor_update": status.FORBIDDEN,
        "supervisor_delete": status.FORBIDDEN,
        "supervisor_invite": status.FORBIDDEN,
    }

    def _get_supervisor_create_data(self, t_project):
        return {}

    def _get_supervisor_update_data(self, t_project):
        return {}

    def _get_supervisor_invite_data(self, project_id=None):
        return {}

    def test_list_supervisors(self, api_client, t_project):  # noqa: D102
        url = reverse("v1:project-supervisor-list", args=[t_project.education_id, t_project.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["supervisor_list"]

    def test_create_supervisor(self, api_client, t_project):  # noqa: D102
        url = reverse("v1:project-supervisor-list", args=[t_project.education_id, t_project.id])
        data = self._get_supervisor_create_data(t_project)
        response = api_client.post(url, data)
        assert response.status_code == self.expected_status_codes["supervisor_create"]

        if response.status_code == status.CREATED:
            assert response.data["user"]["id"] == data["user_id"]

    def test_update_supervisor(self, api_client, t_project, supervisor):  # noqa: D102
        url = reverse("v1:project-supervisor-detail", args=[t_project.education_id, t_project.id, supervisor.id])
        response = api_client.put(url, self._get_supervisor_update_data(t_project))
        assert response.status_code == self.expected_status_codes["supervisor_update"]

    def test_delete_supervisor(self, api_client, t_project, supervisor):  # noqa: D102
        url = reverse("v1:project-supervisor-detail", args=[t_project.education_id, t_project.id, supervisor.id])
        response = api_client.delete(url)
        assert response.status_code == self.expected_status_codes["supervisor_delete"]

    def test_invite_supervisor(self, api_client, t_project):  # noqa: D102
        url = reverse("v1:project-supervisor-invite", args=[t_project.education_id, t_project.id])
        data = self._get_supervisor_invite_data(t_project.id)
        response = api_client.post(url, data)
        assert response.status_code == self.expected_status_codes["supervisor_invite"]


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
    """Tests for an office member in t_project.

    Office members can manage the ProjectSupervisor.
    """

    expected_status_codes = {
        "supervisor_list": status.OK,
        "supervisor_create": status.CREATED,
        "supervisor_update": status.OK,
        "supervisor_delete": status.NO_CONTENT,
        "supervisor_invite": status.CREATED,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_office_member)

    def _get_supervisor_create_data(self, t_project):
        return {
            "project_id": t_project.id,
            "user_id": UserFactory().id,  # type: ignore
        }

    def _get_supervisor_update_data(self, t_project):
        return {
            "project_id": t_project.id,
            "user_id": UserFactory().id,  # type: ignore
        }

    def _get_supervisor_invite_data(self, project_id=None):  # noqa: D102
        return {
            "project_id": project_id,
            "name": "Metis Supervisor",
            "emails": ["metis.supervisor@ugent.be"],
        }

    def test_supervisor_list_does_not_query_the_emails_per_supervisor(self, api_client, t_project):
        """Regression for METIS-BACKEND-8T: every supervisor used to cost an extra email query."""
        url = reverse("v1:project-supervisor-list", args=[t_project.education_id, t_project.id])
        supervisors = [ProjectSupervisorFactory(project=t_project) for _ in range(2)]

        def count_queries() -> tuple[int, list]:
            with CaptureQueriesContext(connection) as queries:
                response = api_client.get(url)
                assert response.status_code == status.OK
            return len(queries), response.data

        count_queries()  # warm up the per-process content type cache
        queries_for_two_supervisors, _ = count_queries()

        supervisors += [ProjectSupervisorFactory(project=t_project) for _ in range(2)]
        queries_for_four_supervisors, data = count_queries()

        assert queries_for_four_supervisors == queries_for_two_supervisors
        assert len(data) == 4
        assert sorted(row["email_addresses"][0]["email"] for row in data) == sorted(
            supervisor.user.email for supervisor in supervisors
        )

    def test_invite_supervisor_invalid_email_rejected(self, api_client, t_project):  # noqa: D102
        """Regression METIS-BACKEND-8K: malformed emails must not create users with poisoned addresses."""
        url = reverse("v1:project-supervisor-invite", args=[t_project.education_id, t_project.id])
        data = self._get_supervisor_invite_data(t_project.id)
        data["emails"] = ["laure.decreton@ugent.be>"]

        response = api_client.post(url, data)

        assert response.status_code == status.BAD_REQUEST
        assert not User.objects.filter(email="laure.decreton@ugent.be>").exists()
