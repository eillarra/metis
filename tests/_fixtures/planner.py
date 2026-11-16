"""Builders for TOPS questionings and the data a planning proposal needs."""

from metis.models import ProjectPlace, Questioning, Student
from tests._factories.places import PlaceFactory
from tests._factories.rel import FormResponseFactory
from tests._factories.stages.project_places import ProjectPlaceAvailabilityFactory, ProjectPlaceFactory
from tests._factories.stages.projects import PeriodFactory, ProjectFactory
from tests._factories.stages.questionings import QuestioningFactory
from tests._factories.stages.students import StudentFactory
from tests._factories.users import UserFactory


DEFAULT_TOPS_FORM_DEFINITION = {"type": "project_places", "num_tops": 2}


def create_tops_questioning(*, project=None, form_definition: dict | None = None) -> Questioning:
    """Create a TOPS questioning targeting students, with its own period when no project is given."""
    project = project or ProjectFactory()
    period = PeriodFactory(project=project, program_internship__block__program=project.program)
    return QuestioningFactory(
        project=project,
        period=period,
        type=Questioning.STUDENT_TOPS,
        target_group="students",
        form_definition=form_definition or dict(DEFAULT_TOPS_FORM_DEFINITION),
    )


def add_places(questioning: Questioning, names: list[str], *, max_students: int = 2) -> list[ProjectPlace]:
    """Add available project places for the questioning period."""
    project_places = []

    for name in names:
        place = PlaceFactory(education=questioning.project.education, name=name)
        project_place = ProjectPlaceFactory(project=questioning.project, place=place)
        ProjectPlaceAvailabilityFactory(project_place=project_place, period=questioning.period, min=1, max=max_students)
        project_places.append(project_place)

    return project_places


def add_student(questioning: Questioning, *, response_data: dict | None = None) -> Student:
    """Add a student to the questioning period, with an optional form response."""
    student = StudentFactory(
        project=questioning.project,
        block=questioning.period.program_internship.block,
        user=UserFactory(),
    )

    if response_data is not None:
        FormResponseFactory(questioning=questioning, content_object=student, data=response_data)

    return student
