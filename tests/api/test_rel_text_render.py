import pytest
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse
from rest_framework import status

from metis.models.rel import TextEntry
from tests._factories.stages.internships import InternshipFactory
from tests._factories.stages.students import StudentFactory


@pytest.mark.django_db
class TestTextEntryRender:
    @pytest.fixture
    def t_student(self):
        return StudentFactory()

    @pytest.fixture
    def t_internship(self, t_project):
        # Create an internship linked to the project
        # Ensure student is also linked to the same project
        student = StudentFactory(project=t_project)
        return InternshipFactory(period__project=t_project, project=t_project, student=student)

    @pytest.fixture
    def text_entry(self, t_internship):
        project = t_internship.period.project
        return TextEntry.objects.create(
            content_object=project,
            code="signature",
            version=1,
            title_en="Sign here",
            title_nl="Teken hier",
            text_en="I {{ student.user.first_name }} agree.",
            text_nl="Ik {{ student.user.first_name }} ga akkoord.",
        )

    def test_anonymous_render(self, api_client, text_entry):
        ct = ContentType.objects.get_for_model(text_entry.content_object)
        url = reverse("v1:text-render", args=[ct.id, text_entry.object_id, text_entry.pk])

        response = api_client.post(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_manager_render(self, api_client, t_office_member, text_entry, t_internship):
        """Manager can render for any student."""
        api_client.force_authenticate(user=t_office_member)
        ct = ContentType.objects.get_for_model(text_entry.content_object)
        url = reverse("v1:text-render", args=[ct.id, text_entry.object_id, text_entry.pk])

        # Pass student_id
        student = t_internship.student
        response = api_client.post(url, {"student_id": student.pk})

        assert response.status_code == status.HTTP_200_OK
        assert "rendered_text" in response.data
        assert student.user.first_name in response.data["rendered_text"]

    def test_student_connected_render(self, api_client, text_entry, t_internship):
        """Student connected to project can render text."""
        student = t_internship.student
        api_client.force_authenticate(user=student.user)

        ct = ContentType.objects.get_for_model(text_entry.content_object)
        url = reverse("v1:text-render", args=[ct.id, text_entry.object_id, text_entry.pk])

        response = api_client.post(url)
        assert response.status_code == status.HTTP_200_OK
        assert student.user.first_name in response.data["rendered_text"]

    def test_student_unconnected_render(self, api_client, t_student, text_entry):
        """Student NOT connected to project CANNOT render text."""
        # t_student is a fresh student, not linked to the project of text_entry
        api_client.force_authenticate(user=t_student.user)

        ct = ContentType.objects.get_for_model(text_entry.content_object)
        url = reverse("v1:text-render", args=[ct.id, text_entry.object_id, text_entry.pk])

        response = api_client.post(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN
