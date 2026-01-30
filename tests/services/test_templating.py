import pytest
from django.contrib.sites.models import Site

from metis.services.templating import get_preview_context, render_context
from tests._factories import (
    InternshipFactory,
    PeriodFactory,
    ProjectFactory,
    StudentFactory,
    UserFactory,
)


@pytest.mark.django_db
def test_render_context():
    """Test that render_context correctly renders a Django template."""
    body = "Hello {{ name }}! Welcome to {{ base_url }}."
    context = {"name": "World"}

    # Ensure a Site object exists (usually created by default or migrations, but good to be safe/aware)
    Site.objects.get_current()

    result = render_context(body, context)

    assert "Hello World!" in result
    assert "https://" in result


@pytest.mark.django_db
def test_render_context_with_nested_variables():
    """Test standard dictionary access in context."""
    body = "Student: {{ student.name }}"
    context = {"student": {"name": "Alice"}}
    result = render_context(body, context)
    assert result == "Student: Alice"


@pytest.mark.django_db
def test_render_context_base_url_override():
    """Test that explicit base_url in context is respected."""
    body = "Go to {{ base_url }}"
    context = {"base_url": "http://localhost:8000"}
    result = render_context(body, context)
    assert result == "Go to http://localhost:8000"


@pytest.mark.django_db
def test_get_preview_context_respects_user():
    """Test that get_preview_context respects the user passed."""
    # Setup
    project = ProjectFactory()
    period = PeriodFactory(project=project)

    # User/Student A
    user_a = UserFactory(username="student_a")
    student_a = StudentFactory(user=user_a, project=project)
    internship_a = InternshipFactory(student=student_a, period=period)

    # User/Student B
    user_b = UserFactory(username="student_b")
    student_b = StudentFactory(user=user_b, project=project)
    internship_b = InternshipFactory(student=student_b, period=period)

    # Test for Student A
    context_a = get_preview_context(project=project, user=user_a)
    assert context_a["student"] == student_a
    assert context_a["internship"] == internship_a
    assert context_a["user"] == user_a

    # Test for Student B
    context_b = get_preview_context(project=project, user=user_b)
    assert context_b["student"] == student_b
    assert context_b["internship"] == internship_b
    assert context_b["user"] == user_b


@pytest.mark.django_db
def test_get_preview_context_fallback_admin():
    """Test that get_preview_context falls back to random student if user matches no student."""
    # Setup
    project = ProjectFactory()
    period = PeriodFactory(project=project)

    # Student in project
    student = StudentFactory(project=project)
    internship = InternshipFactory(student=student, period=period)

    # Admin User (not in project)
    admin_user = UserFactory(username="admin", is_superuser=True)

    context = get_preview_context(project=project, user=admin_user)

    # Should find *some* student
    assert context["student"] == student
    assert context["internship"] == internship
    assert context["user"] == student.user


@pytest.mark.django_db
def test_get_preview_context_student_no_internship():
    """Test that get_preview_context does not show random internship if student works but has no internship."""
    # Setup
    project = ProjectFactory()

    user_c = UserFactory(username="student_c")
    student_c = StudentFactory(user=user_c, project=project)

    # Make sure there is another student with internship to ensure we don't pick them randomly
    other_student = StudentFactory(project=project)
    period = PeriodFactory(project=project)
    InternshipFactory(student=other_student, period=period)

    context = get_preview_context(project=project, user=user_c)

    assert context["student"] == student_c
    assert "internship" not in context


@pytest.mark.django_db
def test_get_preview_context_overrides():
    """Test that explicit IDs override derived context."""
    project = ProjectFactory()
    period = PeriodFactory(project=project)

    # Scenario: Student A and B
    student_a = StudentFactory(project=project)
    internship_a = InternshipFactory(student=student_a, period=period)

    student_b = StudentFactory(project=project)
    internship_b = InternshipFactory(student=student_b, period=period)

    # 1. Request with student_id override
    # Pass project, but want specific student
    context = get_preview_context(project=project, student_id=student_b.pk)
    assert context["student"] == student_b
    # If student is passed, we should find their internship if it exists
    assert context["internship"] == internship_b


@pytest.mark.django_db
def test_get_preview_context_questioning_fallback_admin():
    """Test that get_preview_context falls back to random student for questioning if admin user."""
    from tests._factories.stages.questionings import QuestioningFactory

    project = ProjectFactory()
    student = StudentFactory(project=project)

    questioning = QuestioningFactory(project=project, target_group="students", form_definition={})

    admin_user = UserFactory(username="admin", is_superuser=True)

    context = get_preview_context(questioning=questioning, user=admin_user)

    assert context["student"] == student
    assert context["user"] == student.user
