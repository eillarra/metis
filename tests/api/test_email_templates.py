from http import HTTPStatus as status

import pytest
from django.urls import reverse


@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "template_list": status.FORBIDDEN,
        "template_detail": status.FORBIDDEN,
        "template_update_delete": status.FORBIDDEN,
    }

    def test_list_email_templates(self, api_client):  # noqa: D102
        url = reverse("v1:email-template-list")
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["template_list"]

    def test_retrieve_email_template(self, api_client, t_email_template):  # noqa: D102
        url = reverse("v1:email-template-detail", args=[t_email_template.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["template_detail"]

    def test_update_email_template(self, api_client, t_email_template):  # noqa: D102
        url = reverse("v1:email-template-detail", args=[t_email_template.id])
        data = {"name": "Updated Template Name"}
        response = api_client.put(url, data)
        assert response.status_code == self.expected_status_codes["template_update_delete"]

    def test_delete_email_template(self, api_client, t_email_template):
        """Test deleting an email template."""
        url = reverse("v1:email-template-detail", args=[t_email_template.id])
        response = api_client.delete(url)
        assert response.status_code == self.expected_status_codes["template_update_delete"]


class TestForAuthenticated(TestForAnonymous):
    """Tests for authenticated users."""

    expected_status_codes: dict[str, status] = {
        "template_list": status.OK,
        "template_detail": status.OK,
        "template_update_delete": status.METHOD_NOT_ALLOWED,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_random_user):  # noqa: D102
        api_client.force_authenticate(user=t_random_user)


class TestForOfficeMember(TestForAuthenticated):
    """Tests for an office member in t_education."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_office_member)
