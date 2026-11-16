import pytest
from django.urls import reverse

from tests._factories import ProjectFactory
from tests._factories.stages.students import StudentFactory


pytestmark = pytest.mark.site


@pytest.mark.django_db
def test_student_of_another_project_in_the_same_education_is_forbidden(client, t_education, t_project):
    """A student only accesses the student area of their own project."""
    student = StudentFactory(project=t_project)
    other_project = ProjectFactory(education=t_education)
    client.force_login(student.user)
    url = reverse("student_area", args=[t_education.code, other_project.id])

    assert client.get(url).status_code == 403


@pytest.mark.django_db
def test_anonymous_user_is_redirected_to_login(client, t_education, t_project):
    """Anonymous users are sent to the login page."""
    url = reverse("student_area", args=[t_education.code, t_project.id])

    assert client.get(url).status_code == 302
