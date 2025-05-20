from http import HTTPStatus as status

import pytest
from django.urls import reverse

from metis.utils.factories import EmailTemplateFactory


@pytest.fixture()
def email_template(t_education):
    """Return a sample EmailTemplate instance for an education."""
    return EmailTemplateFactory(education=t_education)


@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "education_template_list": status.FORBIDDEN,
        "education_template_detail": status.FORBIDDEN,
        "education_template_update": status.FORBIDDEN,
        "education_template_delete": status.FORBIDDEN,
    }

    def _get_template_create_data(self, education):
        return {}

    def _get_template_update_data(self, education):
        return {}

    def _get_template_partial_update_data(self):
        return {}

    def test_list_email_templates(self, api_client, email_template):  # noqa: D102
        url = reverse("v1:education-email-template-list", args=[email_template.education_id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["education_template_list"]

    def test_retrieve_email_template(self, api_client, email_template):  # noqa: D102
        url = reverse("v1:education-email-template-detail", args=[email_template.education_id, email_template.id])
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["education_template_detail"]

    def test_update_email_template(self, api_client, t_education, email_template):  # noqa: D102
        url = reverse("v1:education-email-template-detail", args=[email_template.education_id, email_template.id])
        data = self._get_template_update_data(t_education) | {"education_id": email_template.education_id}
        response = api_client.put(url, data)
        assert response.status_code == self.expected_status_codes["education_template_update"]

    def test_partial_update_email_template(self, api_client, t_education, email_template):  # noqa: D102
        url = reverse("v1:education-email-template-detail", args=[t_education.id, email_template.id])
        response = api_client.patch(url, self._get_template_partial_update_data())
        assert response.status_code == self.expected_status_codes["education_template_update"]

    def test_delete_email_template(self, api_client, t_education):  # noqa: D102
        email_template = EmailTemplateFactory(education=t_education)
        url = reverse("v1:education-email-template-detail", args=[t_education.id, email_template.id])
        response = api_client.delete(url)
        assert response.status_code == self.expected_status_codes["education_template_delete"]


class TestForAuthenticated(TestForAnonymous):
    """Tests for authenticated users."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_random_user):  # noqa: D102
        api_client.force_authenticate(user=t_random_user)


class TestForOfficeMember(TestForAuthenticated):
    """Tests for an office member in t_education."""

    expected_status_codes: dict[str, status] = {
        "education_template_list": status.OK,
        "education_template_detail": status.OK,
        "education_template_update": status.OK,
        "education_template_delete": status.NO_CONTENT,
    }

    def _get_template_update_data(self, education):
        return {
            "education_id": education.id,
            "code": "updated_code_that_wont_change",
            "subject": "Updated template subject",
            "body": "Updated template body",
        }

    def _get_template_partial_update_data(self):
        return {
            "subject": "Updated template subject",
        }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_office_member)

    def test_partial_update_read_only_fields(self, api_client, t_education, email_template):  # noqa: D102
        url = reverse("v1:education-email-template-detail", args=[t_education.id, email_template.id])
        response = api_client.patch(url, {"code": "new_code"})
        assert response.status_code == status.OK
        assert response.data["code"] == email_template.code
