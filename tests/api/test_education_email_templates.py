from http import HTTPStatus as status

import pytest
from django.urls import reverse

from tests._factories import EmailTemplateFactory, ProjectFactory
from tests._factories.stages.internships import InternshipFactory
from tests._factories.stages.students import StudentFactory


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

    def test_render_missing_file_type_tag_renders_placeholder(self, api_client, t_education, t_project):  # noqa: D102
        """A missing file-type tag renders a `#not-found-{code}` placeholder, not an error."""
        student = StudentFactory(project=t_project)
        internship = InternshipFactory(period__project=t_project, project=t_project, student=student)
        template = EmailTemplateFactory(
            education=t_education,
            subject="Hello {{ user.first_name }}",
            body="See the guide: {{ project.get_shared_url_nonexistent }}",
        )
        url = reverse("v1:education-email-template-render", args=[t_education.id, template.id])
        response = api_client.post(url, {"internship_id": internship.pk}, format="json")
        assert response.status_code == status.OK
        assert "#not-found-nonexistent" in response.data["rendered_body"]
        assert "Error rendering body" not in response.data["rendered_body"]

    def test_render_missing_document_type_tag_renders_placeholder(self, api_client, t_education, t_project):  # noqa: D102
        """A missing document-type tag renders a `#not-found-{code}` placeholder, not an error."""
        student = StudentFactory(project=t_project)
        internship = InternshipFactory(period__project=t_project, project=t_project, student=student)
        template = EmailTemplateFactory(
            education=t_education,
            subject="Hello {{ user.first_name }}",
            body="Get your doc: {{ internship.get_shared_document_url_CERTIFICATE }}",
        )
        url = reverse("v1:education-email-template-render", args=[t_education.id, template.id])
        response = api_client.post(url, {"internship_id": internship.pk}, format="json")
        assert response.status_code == status.OK
        assert "#not-found-CERTIFICATE" in response.data["rendered_body"]
        assert "Error rendering body" not in response.data["rendered_body"]

    def test_render_rejects_student_from_other_education(self, api_client, t_education):  # noqa: D102
        """A student from another education cannot be used as preview context."""
        other_student = StudentFactory()
        template = EmailTemplateFactory(education=t_education, body="{{ student.user.email }}")
        url = reverse("v1:education-email-template-render", args=[t_education.id, template.id])
        response = api_client.post(url, {"student_id": other_student.pk}, format="json")
        assert response.status_code == status.FORBIDDEN

    def test_render_rejects_project_from_other_education(self, api_client, t_education):  # noqa: D102
        """A project from another education cannot be used as preview context."""
        other_project = StudentFactory().project
        template = EmailTemplateFactory(education=t_education, body="{{ student.user.email }}")
        url = reverse("v1:education-email-template-render", args=[t_education.id, template.id])
        response = api_client.post(url, {"project_id": other_project.pk}, format="json")
        assert response.status_code == status.FORBIDDEN

    def test_render_uses_project_id_when_latest_project_has_no_internships(self, api_client, t_education, t_project):  # noqa: D102
        """`project_id` scopes the preview to the active project, not the latest one.

        Reproduces the geneeskunde regression: the newest project in an education
        may have students but no internships yet. Without an explicit project_id
        the preview falls into the empty-data branch; sending the active
        project_id makes the preview render real internship data.
        """
        # Active project (t_project) has a real internship.
        student = StudentFactory(project=t_project)
        internship = InternshipFactory(period__project=t_project, project=t_project, student=student)

        # A newer project in the same education has students but no internships.
        newer_project = ProjectFactory(education=t_education, program=t_project.program)
        StudentFactory(project=newer_project)

        template = EmailTemplateFactory(
            education=t_education,
            subject="Stage: {{ internship.student.name }}",
            body="Internship {{ internship.id }} for {{ internship.student.name }}",
        )
        url = reverse("v1:education-email-template-render", args=[t_education.id, template.id])

        # Without project_id: newest project wins, no internship -> empty data.
        without = api_client.post(url, {"subject": template.subject, "body": template.body}, format="json")
        assert without.status_code == status.OK
        assert "Internship  for" in without.data["rendered_body"]  # empty internship

        # With project_id: active project wins, real internship data.
        with_project = api_client.post(
            url,
            {"subject": template.subject, "body": template.body, "project_id": t_project.id},
            format="json",
        )
        assert with_project.status_code == status.OK
        assert str(internship.id) in with_project.data["rendered_body"]
        assert internship.student.name in with_project.data["rendered_body"]
