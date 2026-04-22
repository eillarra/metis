from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from django.db.models import QuerySet

from .models import SpartaDiscipline, SpartaInternship, SpartaPeriod, SpartaPlace, SpartaProject, SpartaStudent


logger = logging.getLogger(__name__)


if TYPE_CHECKING:
    from metis.models.stages import Project


class Lacedeamon:
    """Class responsible for the data retrieval from the legacy SPARTA database.

    Data can be retrieved using some simple Django models and the Django ORM,
    and then shared with DICT using a standard API.

    Lacedeamon was the son of Zeus. He was the king of Sparta.
    """

    # Fallback mapping when ``Project.config.sparta_id`` is not set.
    # TODO: remove once all Sparta-linked projects have ``sparta_id`` in their config.
    projects: dict[tuple[str, int], int] = {
        ("geneeskunde", 2020): 10,
        ("geneeskunde", 2021): 9,
        ("geneeskunde", 2022): 12,
        ("geneeskunde", 2023): 14,
        ("geneeskunde", 2024): 16,
        ("geneeskunde", 2025): 20,
        ("geneeskunde", 2026): 22,
        ("revaki", 2022): 11,
        ("revaki", 2023): 13,
        ("revaki", 2024): 15,
        ("revaki", 2025): 19,
        ("revaki", 2026): 21,
    }

    def __init__(self, education_code: str, year: int = 2024) -> None:
        """Look up the Sparta project ID from Project.config, falling back to the hardcoded dict.

        :param education_code: The Metis education code.
        :param year: The Metis project year.
        :raises ValueError: If no Sparta project ID is found for the given education and year.
        """
        self.education_code = education_code
        self.year = year
        self.project_id = self._resolve_sparta_id(education_code, year)
        self.project = SpartaProject.objects.get(id=self.project_id)

    @classmethod
    def from_project(cls, project: Project) -> Lacedeamon:
        """Construct a Lacedeamon from a Metis Project, reading ``sparta_id`` from its config.

        :param project: The Metis Project to link to Sparta.
        :returns: A Lacedeamon instance configured for the given project.
        :raises ValueError: If the project has no ``sparta_id`` in its config and no fallback exists.
        """
        instance = cls.__new__(cls)
        instance.education_code = project.education.code
        instance.year = int(project.name) if project.name.isdigit() else 0
        instance.project_id = cls._resolve_sparta_id_from_project(project)
        instance.project = SpartaProject.objects.get(id=instance.project_id)
        return instance

    @staticmethod
    def _resolve_sparta_id(education_code: str, year: int) -> int:
        """Resolve the Sparta project ID from Project.config, then the hardcoded dict.

        :param education_code: The Metis education code.
        :param year: The Metis project year.
        :returns: The Sparta project ID.
        :raises ValueError: If no Sparta project ID is found.
        """
        from metis.models.stages import Project

        try:
            project = Project.objects.get(education__code=education_code, name=str(year))
            sparta_id = project.configuration.get("sparta_id")
            if sparta_id is not None:
                return sparta_id
        except Project.DoesNotExist:
            pass

        try:
            return Lacedeamon.projects[(education_code, year)]
        except KeyError as err:
            raise ValueError(f"No Sparta project found for education code {education_code} and year {year}") from err

    @staticmethod
    def _resolve_sparta_id_from_project(project: Project) -> int:
        """Resolve the Sparta project ID from a Project's config, then the hardcoded dict.

        :param project: The Metis Project.
        :returns: The Sparta project ID.
        :raises ValueError: If no Sparta project ID is found.
        """
        sparta_id = project.configuration.get("sparta_id")
        if sparta_id is not None:
            return sparta_id

        education_code = project.education.code
        year = int(project.name) if project.name.isdigit() else 0
        try:
            return Lacedeamon.projects[(education_code, year)]
        except KeyError as err:
            raise ValueError(f"No Sparta project found for education code {education_code} and year {year}") from err

    def get_periods(self) -> QuerySet[SpartaPeriod]:
        """Return a list of periods."""
        return SpartaPeriod.objects.filter(project=self.project)

    def get_disciplines(self) -> QuerySet[SpartaDiscipline]:
        """Return a list of disciplines."""
        return SpartaDiscipline.objects.filter(project=self.project)

    def get_internships(self) -> QuerySet[SpartaInternship]:
        """Return a list of internships.

        :returns: A queryset of Sparta internships for the linked Sparta project.
        """
        return SpartaInternship.objects.filter(project=self.project_id).select_related("discipline", "student")

    def get_internships_with_evaluations(self) -> QuerySet[SpartaInternship]:
        """Return internships with optimized prefetching for evaluations."""
        return (
            SpartaInternship.objects.filter(project=self.project_id)
            .filter(period_id__gt=0, place_id__gt=0)
            .select_related("discipline", "student", "place", "period")
            .prefetch_related("student__monitors")
        )

    def get_internships_with_evaluations_retry(self, max_retries: int = 3) -> QuerySet[SpartaInternship]:
        """Return internships with optimized prefetching for evaluations, with retry logic."""
        import time

        from django.db import DatabaseError, OperationalError

        for attempt in range(max_retries):
            try:
                return self.get_internships_with_evaluations()
            except (DatabaseError, OperationalError) as e:
                if attempt == max_retries - 1:
                    raise e

                # Wait before retrying (exponential backoff)
                wait_time = 2**attempt
                time.sleep(wait_time)

        # This should never be reached, but just in case
        return self.get_internships_with_evaluations()

    def get_places(self) -> QuerySet[SpartaPlace]:
        """Return a list of places where internships have been done."""
        return SpartaPlace.objects.filter(internships__project=self.project_id).distinct()

    def get_students(self) -> QuerySet[SpartaStudent]:
        """Return a list of students.

        :returns: A queryset of Sparta students for the linked Sparta project.
        """
        return SpartaStudent.objects.filter(project=self.project_id).prefetch_related("group")

    def get_student_by_email(self, email: str) -> SpartaStudent | None:
        """Return a student by email.

        :param email: The student's email address.
        :returns: The matching Sparta student, or None if not found.
        """
        return SpartaStudent.objects.filter(email=email).first()

    def get_student_by_number(self, number: str) -> SpartaStudent | None:
        """Return a student by number.

        :param number: The student's number.
        :returns: The matching Sparta student, or None if not found.
        """
        return SpartaStudent.objects.filter(number=number).first()

    def check_sparta_connection(self) -> bool:
        """Check if the SPARTA database connection is working."""
        try:
            # Simple query to test the connection
            return SpartaProject.objects.using("sparta").filter(id=self.project_id).exists()
        except Exception as e:
            logger.error(f"SPARTA database connection check failed: {e}")
            return False

    def get_evaluations_for_internships(self, internships) -> dict:
        """Get all evaluations for the given internships in a single query."""
        from .models import SpartaEvaluation

        # Get all evaluation data in one query
        internship_data = []
        for internship in internships:
            internship_data.append(
                {
                    "project": internship.project.id,
                    "period": internship.period.id,
                    "student": internship.student.id,
                    "place": internship.place.id,
                }
            )

        if not internship_data:
            return {}

        # Build Q objects for OR conditions
        from django.db.models import Q

        q_objects = Q()
        for data in internship_data:
            q_objects |= Q(
                project=data["project"],
                period=data["period"],
                student=data["student"],
                place=data["place"],
                is_final=True,
                is_active=True,
            )

        # Fetch all evaluations with related data in one query
        evaluations = (
            SpartaEvaluation.objects.filter(q_objects)
            .select_related("updated_by")
            .prefetch_related("updated_by__contacts", "items")
        )  # Group evaluations by internship key
        eval_dict = {}
        for evaluation in evaluations:
            key = (
                evaluation.project.id,
                evaluation.period.id,
                evaluation.student.id,
                evaluation.place.id,
            )
            if key not in eval_dict:
                eval_dict[key] = []
            eval_dict[key].append(evaluation)

        return eval_dict
