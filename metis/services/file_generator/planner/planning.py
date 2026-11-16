from datetime import datetime

import polars as pl
from django.utils.text import slugify
from pydantic import BaseModel

from metis.models import ProjectPlaceAvailability, Questioning
from metis.services.planner.hungarian import hungarian_optimizer
from metis.services.planner.utils import find_students_for_places

from ..excel import Excel, ExcelSheet


class PlanningOptionsError(ValueError):
    """Raised when planning options refer to objects outside the questioning's target group."""


class PlanningExcelOptions(BaseModel):
    """Options for the PlanningExcel class."""

    students_with_first_choice: list[int] | None = None
    students_to_skip: list[int] | None = None
    places_with_students: list[int] | None = None
    places_to_skip: list[int] | None = None


class PlanningExcel(Excel):
    """Generate an Excel file with a planning proposal.

    Options that cannot be applied are recorded in the Configuration sheet as notes.
    """

    def __init__(self, questioning: Questioning, *, options: dict | None = None):
        self.questioning = questioning
        self.options = PlanningExcelOptions(**options or {})
        self.notes: list[str] = []
        self._process_data()

    def _process_data(self):
        questioning = self.questioning
        project_places_with_availability = questioning.project.project_places.filter(
            availability_set__period=questioning.period, availability_set__min__gt=0
        )
        target_places = project_places_with_availability.exclude(id__in=self.options.places_to_skip or [])
        target_student_ids = set(questioning.get_target_group().values_list("id", flat=True))
        all_target_student_ids = set(target_student_ids)

        # check if there are places of students to skip, based on options
        # places were already filtered on `target_places`
        if self.options.students_to_skip is not None:
            for student_id in self.options.students_to_skip:
                if student_id not in target_student_ids:
                    raise PlanningOptionsError(f"Student with id {student_id} is not part of the target group")
                target_student_ids.remove(student_id)

        # work the data
        availabilities = {
            a.project_place_id: a.max  # type: ignore
            for a in ProjectPlaceAvailability.objects.filter(period=questioning.period)
        }
        responses = {
            response.object_id: response.data.get("tops")
            for response in questioning.responses.all()
            if response.object_id in all_target_student_ids
        }
        student_tops = [
            (student_id, tops) for student_id, tops in responses.items() if tops and student_id in target_student_ids
        ]
        project_place_availability = {
            project_place.id: availabilities[project_place.id] for project_place in target_places
        }

        # check if there are preassigned pairs, based on options
        preassigned_pairs = []
        preassigned_students = set()
        remaining_availability = dict(project_place_availability)

        if self.options.students_with_first_choice is not None:
            for student_id in dict.fromkeys(self.options.students_with_first_choice):
                student_id = int(student_id)
                if student_id not in all_target_student_ids:
                    raise PlanningOptionsError(f"Student with id {student_id} is not part of the target group")
                if student_id not in target_student_ids:
                    self.notes.append(
                        f"Student with id {student_id} is left out via the skip option: first choice skipped."
                    )
                    continue

                tops = responses.get(student_id)
                if not tops:
                    if student_id not in responses:
                        reason = "did not respond"
                    elif tops is None:
                        reason = "answered without tops"
                    else:
                        reason = "has empty tops"
                    self.notes.append(
                        f"Student with id {student_id} {reason}: "
                        "first choice skipped and student left out of the planning."
                    )
                    continue

                first_place_id = tops[0]
                if remaining_availability.get(first_place_id, 0) <= 0:
                    self.notes.append(
                        f"Student with id {student_id} cannot get their first choice: "
                        "no availability left for that place."
                    )
                    continue

                remaining_availability[first_place_id] -= 1
                preassigned_pairs.append((student_id, first_place_id))
                preassigned_students.add(student_id)

        if self.options.places_with_students is not None:
            top_students_for_places = find_students_for_places(student_tops, self.options.places_with_students)
            for place_id, student_ids in top_students_for_places.items():
                if remaining_availability.get(place_id, 0) <= 0:
                    self.notes.append(
                        f"Project place with id {place_id} has no availability left: forced assignment skipped."
                    )
                    continue

                forced = False
                for student_id in student_ids:
                    if student_id in preassigned_students:
                        continue
                    remaining_availability[place_id] -= 1
                    preassigned_pairs.append((student_id, place_id))
                    preassigned_students.add(student_id)
                    forced = True
                    break

                if not forced:
                    self.notes.append(
                        f"Project place with id {place_id} has no available student: forced assignment skipped."
                    )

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
        keys = [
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
        ]
        values = [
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
        ]

        for index, note in enumerate(self.notes, start=1):
            keys.append(f"note_{index}")
            values.append(note)

        df = pl.DataFrame({"key": keys, "value": values})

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
