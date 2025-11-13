"""Test student area view with students enrolled in multiple blocks."""

import pytest

from metis.models import Student
from metis.site.views.student_area import StudentAreaView
from metis.utils.factories import StudentFactory, UserFactory


@pytest.fixture
def user_in_multiple_blocks(db, t_project):
    """Create a user enrolled in multiple blocks for the same project."""
    user = UserFactory()
    program = t_project.program
    blocks = list(program.blocks.all()[:2])  # Get first two blocks

    # Ensure blocks have different positions for predictable ordering
    blocks[0].position = 1
    blocks[0].save()
    blocks[1].position = 2
    blocks[1].save()

    # Create student records for both blocks
    student1 = StudentFactory(project=t_project, user=user, block=blocks[0])
    student2 = StudentFactory(project=t_project, user=user, block=blocks[1])

    return user, student1, student2


@pytest.mark.site
class TestStudentAreaMultipleBlocks:
    """Test student area functionality with students in multiple blocks."""

    def test_multiple_student_records_allowed(self, t_project, user_in_multiple_blocks):
        """Verify that a user can have multiple Student records for the same project."""
        user, student1, student2 = user_in_multiple_blocks

        # Verify we have multiple student records
        assert Student.objects.filter(user=user, project=t_project).count() == 2
        assert student1.block != student2.block
        assert student1.project == student2.project == t_project
        assert student1.user == student2.user == user

    def test_get_student_set_includes_all_blocks(self, rf, t_project, user_in_multiple_blocks):
        """The student_set should include students from all blocks."""
        user, student1, student2 = user_in_multiple_blocks

        # Create a request
        request = rf.get(f"/stages/{t_project.education.code}/{t_project.id}/")
        request.user = user

        # Create the view and set kwargs
        view = StudentAreaView()
        view.request = request
        view.kwargs = {"education_code": t_project.education.code, "project_id": t_project.id}

        # Get the student set
        student_set = view.get_student_set(user)

        # Should include both students
        assert student_set.count() == 2
        assert set(student_set.values_list("id", flat=True)) == {student1.id, student2.id}

    def test_students_in_multiple_blocks_have_same_track(self, t_project, user_in_multiple_blocks):
        """Students in multiple blocks for the same project should have the same track."""
        user, student1, student2 = user_in_multiple_blocks

        # In real usage, students in different blocks of same project have the same track
        # (e.g., doing Ma1 and Ma2 simultaneously in same track)
        # For now, just verify the structure allows this
        assert student1.user == student2.user
        assert student1.project == student2.project
        # Track can be the same or None (not set yet)
        if student1.track and student2.track:
            assert student1.track == student2.track
