from datetime import datetime

import polars as pl
from django.utils.text import slugify
from pydantic import BaseModel

from metis.models import ProjectPlaceAvailability, Questioning
from metis.services.planner.hungarian import hungarian_optimizer
from metis.services.planner.utils import find_students_for_places

from ..excel import Excel, ExcelSheet


class PlanningExcelOptions(BaseModel):
    """Options for the PlanningExcel class."""

    students_with_first_choice: list[int] | None = None
    students_to_skip: list[int] | None = None
    places_with_students: list[int] | None = None
    places_to_skip: list[int] | None = None


class PlanningExcel(Excel):
    """Generate an Excel file with a planning proposal."""

    def __init__(self, questioning: Questioning, *, options: dict | None = None):
        self.questioning = questioning
        self.options = PlanningExcelOptions(**options or {})
        self._process_data()

    def _process_data(self):
        questioning = self.questioning
        project_places_with_availability = questioning.project.project_places.filter(
            availability_set__period=questioning.period, availability_set__min__gt=0
        )
        target_places = project_places_with_availability.exclude(id__in=self.options.places_to_skip or [])
        target_student_ids = set(questioning.get_target_group().values_list("id", flat=True))

        # check if there are places of students to skip, based on options
        # places were already filtered on `target_places`
        if self.options.students_to_skip is not None:
            for student_id in self.options.students_to_skip:
                if student_id not in target_student_ids:
                    raise ValueError(f"Student with id {student_id} not found in tops")
                target_student_ids.remove(student_id)

        # work the data
        availabilities = {
            a.project_place_id: a.max  # type: ignore
            for a in ProjectPlaceAvailability.objects.filter(period=questioning.period)
        }
        student_tops = [
            (response.object_id, response.data["tops"])
            for response in questioning.responses.all()
            if response.data["tops"] is not None and response.object_id in target_student_ids
        ]
        project_place_availability = {
            project_place.id: availabilities[project_place.id] for project_place in target_places
        }
        student_tops_dict = {student_id: tops for student_id, tops in student_tops}

        # check if there are preassigned pairs, based on options
        preassigned_pairs = []
        preassigned_students = set()

        if self.options.students_with_first_choice is not None:
            for student_id in self.options.students_with_first_choice:
                student_id = int(student_id)
                if student_id not in student_tops_dict:
                    raise ValueError(f"Student with id {student_id} not found in tops")
                preassigned_pairs.append((student_id, student_tops_dict[student_id][0]))
                preassigned_students.add(student_id)

        if self.options.places_with_students is not None:
            top_students_for_places = find_students_for_places(student_tops, self.options.places_with_students)
            for place_id, student_ids in top_students_for_places.items():
                for student_id in student_ids:
                    if student_id in preassigned_students:
                        continue
                    preassigned_pairs.append((student_id, place_id))
                    preassigned_students.add(student_id)
                    break

        planning = hungarian_optimizer(
            student_tops, project_place_availability, preassigned_pairs, self.questioning.random_seed
        )

        # massage the data, with real project place names and student names
        for idx, (student_id, project_place_id, rank, preassigned) in enumerate(planning):
            planning[idx] = (
                questioning.get_target_group().get(id=student_id),
                questioning.project.project_places.get(id=project_place_id),
                rank,
                preassigned,
            )

        # sort the planning by student name
        self.planning = sorted(planning, key=lambda x: x[0].reverse_name)

        # make a list of all places, with the assigned students
        places_with_students = {}
        for student, place, _, _ in planning:
            places_with_students.setdefault(place, []).append(student)

        # make a full list of places
        self.list_of_places = []
        for target_place in target_places:
            self.list_of_places.append(
                (target_place, len(places_with_students.get(target_place, [])), availabilities[target_place.id])
            )

        # sort the full list of places by name
        self.list_of_places = sorted(self.list_of_places, key=lambda x: x[0].place.name)

        # set some attributes
        self.created_at = datetime.now()
        self.ranks = {}

        for _, _, rank, _ in planning:
            self.ranks[rank] = self.ranks.get(rank, 0) + 1

        self.ranks = dict(sorted(self.ranks.items()))

    def get_filename(self) -> str:
        """Get the filename of the Excel file, without extension."""
        filename = "_".join(
            [
                "metis",
                self.questioning.project.education.code,
                self.questioning.project.name,
                self.questioning.period.full_name if self.questioning.period else "",
                "planning",
                str(self.questioning.random_seed or ""),
            ]
        )
        return slugify(filename)

    def get_sheets(self) -> list[ExcelSheet]:
        """Generate an Excel file with all the responses of a questioning, based on type."""
        from ..questionings.student_tops import get_student_tops_sheets

        return [
            self.get_planning_sheet(),
            self.get_place_distribution_sheet(),
            get_student_tops_sheets(self.questioning)[0],
            self.get_configuration_sheet(),
        ]

    def get_configuration_sheet(self) -> ExcelSheet:
        """Generate an Excel sheet with the configuration of the questioning."""
        df = pl.DataFrame(
            {
                "key": [
                    "created_at",
                    "project_id",
                    "period_id",
                    "period",
                    "questioning",
                    "type",
                    "random_seed",
                    "s_first",
                    "s_skip",
                    "p_force",
                    "p_skip",
                ],
                "value": [
                    str(self.created_at),
                    str(self.questioning.project_id),
                    str(self.questioning.period_id),
                    self.questioning.period.full_name if self.questioning.period else "",
                    self.questioning.title,
                    self.questioning.type,
                    str(self.questioning.random_seed),
                    ",".join([str(id) for id in self.options.students_with_first_choice or ["-"]]),
                    ",".join([str(id) for id in self.options.students_to_skip or ["-"]]),
                    ",".join([str(id) for id in self.options.places_with_students or ["-"]]),
                    ",".join([str(id) for id in self.options.places_to_skip or ["-"]]),
                ],
            }
        )

        return ExcelSheet(name="Configuration", df=df)

    def get_planning_sheet(self) -> ExcelSheet:
        """Generate an Excel sheet with the planning proposal."""
        student_ids = []
        students = []
        places = []
        project_place_ids = []
        tops = []
        preassigneds = []

        for student, project_place, top, preassigned in self.planning:
            student_ids.append(student.id)
            students.append(student.reverse_name)
            places.append(project_place.place.name)
            project_place_ids.append(project_place.id)
            tops.append(top)
            preassigneds.append(preassigned)

        df = pl.DataFrame(
            {
                "student_id": student_ids,
                "student": students,
                "place": places,
                "project_place_id": project_place_ids,
                "top": tops,
                "preassigned": preassigneds,
            }
        )

        return ExcelSheet(name="Planning", df=df)

    def get_place_distribution_sheet(self) -> ExcelSheet:
        """Generate an Excel sheet with the place distribution."""
        place_ids = []
        place_names = []
        availabilities = []
        assigned = []

        for project_place, assigned_places, availability in self.list_of_places:
            place_ids.append(project_place.id)
            place_names.append(project_place.place.name)
            availabilities.append(availability)
            assigned.append(assigned_places)

        df = pl.DataFrame(
            {
                "place_id": place_ids,
                "place": place_names,
                "availability": availabilities,
                "students": assigned,
            }
        )

        return ExcelSheet(name="Places", df=df)
