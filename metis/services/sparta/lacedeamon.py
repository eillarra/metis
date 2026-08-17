from __future__ import annotations

from typing import TYPE_CHECKING

from django.db.models import QuerySet

from .models import SpartaInternship, SpartaStudent


if TYPE_CHECKING:
    from metis.models.stages import Project


class Lacedeamon:
    """This class is responsible for the data retrieval from the legacy SPARTA database.

    Data can be retrieved using some simple Django models and the Django ORM,
    and then shared with DICT using a standard API.

    Lacedeamon was the son of Zeus. He was the king of Sparta.
    """

    # Fallback mapping when ``Project.config.sparta_id`` is not set.
    # TODO: remove once all Sparta-linked projects have ``sparta_id`` in their config.
    projects: dict[tuple[str, int], int] = {
        ("geneeskunde", 2020): 10,
        ("geneeskunde", 2021): 10,
        ("geneeskunde", 2022): 12,
        ("geneeskunde", 2023): 14,
        ("geneeskunde", 2024): 16,
        ("geneeskunde", 2025): 20,
        ("revaki", 2022): 11,
        ("revaki", 2023): 13,
        ("revaki", 2024): 15,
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

    def get_internships(self) -> QuerySet[SpartaInternship]:
        """Return a list of internships.

        :returns: A queryset of Sparta internships for the linked Sparta project.
        """
        return SpartaInternship.objects.filter(project=self.project_id).select_related("discipline", "student")

    def get_students(self) -> QuerySet[SpartaStudent]:
        """Return a list of students.

        :returns: A queryset of Sparta students for the linked Sparta project.
        """
        return SpartaStudent.objects.filter(project=self.project_id)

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
