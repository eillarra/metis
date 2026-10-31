from typing import TYPE_CHECKING

import polars as pl
from django.contrib.contenttypes.models import ContentType

from metis.models import FormResponse, Questioning, Student

from .base import ExcelSheet


if TYPE_CHECKING:
    from metis.models.stages import Period


def get_student_tops_sheets(questioning: Questioning) -> list[ExcelSheet]:
    """Generate an Excel file with responses from student tops questionings."""
    period = questioning.period
    project_places = list(period.project_places.select_related("place").order_by("place__name"))
    students = list(period.students.select_related("user").order_by("user__last_name", "user__first_name"))
    responses = _get_tops_responses(period, [student.id for student in students])
    updated_at: dict[int, str | None] = {}
    tops: dict[int, dict[int, int]] = {}

    for student in students:
        form_response = responses.get(student.id)
        student_tops = form_response.data["tops"] if form_response else []
        updated_at[student.id] = str(form_response.updated_at) if form_response else None
        tops[student.id] = {}

        for index, project_place_id in enumerate(student_tops) if student_tops else []:
            tops[student.id][project_place_id] = index + 1

    place_names = [project_place.place.name for project_place in project_places]
    data: dict[str, list] = {"updated_at": [], "student": []}

    for name in place_names:
        data[name] = []

    for student in students:
        data["updated_at"].append(updated_at[student.id])
        data["student"].append(student.reverse_name)
        for project_place in project_places:
            data[project_place.place.name].append(tops[student.id].get(project_place.id))

    df = pl.DataFrame(data)

    return [ExcelSheet(name="Tops", df=df)]


def _get_tops_responses(period: Period, student_ids: list[int]) -> dict[int, FormResponse]:
    """Fetch the tops responses of the students in one query.

    :param period: The period the questionings belong to.
    :param student_ids: The students to fetch the responses of.
    :returns: The first response of each student, keyed by student id.
    """
    responses = FormResponse.objects.filter(
        content_type=ContentType.objects.get_for_model(Student),
        object_id__in=student_ids,
        questioning__type=Questioning.STUDENT_TOPS,
        questioning__period=period,
    ).order_by("id")

    by_student: dict[int, FormResponse] = {}

    for response in responses:
        by_student.setdefault(response.object_id, response)

    return by_student
