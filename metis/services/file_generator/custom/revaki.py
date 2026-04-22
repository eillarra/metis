import logging

import polars as pl
from django.db import DatabaseError, OperationalError
from django.utils.text import slugify

from metis.models import Internship, Project, Student
from metis.services.sparta.lacedeamon import Lacedeamon

from ..excel import Excel, ExcelSheet


logger = logging.getLogger(__name__)


class RevakiEvaluationsExcel(Excel):
    """Generate an Excel file with an overview of the project contacts."""

    def __init__(self, year: int):
        self.year = year
        self.deamon = Lacedeamon("revaki", year)
        self.metis_project = None
        self._supervisor_cache = {}

    def get_filename(self) -> str:
        """Get the filename of the Excel file, without extension."""
        filename = "_".join(
            [
                "metis",
                "revaki",
                str(self.year),
                "evaluations",
            ]
        )
        return slugify(filename)

    def get_metis_project(self) -> Project | None:
        """Get the Metis project for this year."""
        if self.metis_project is None:
            try:
                self.metis_project = Project.objects.get(education__code="revaki", name=str(self.year))
            except Project.DoesNotExist:
                logger.warning(f"Metis project not found for REVAKI {self.year}")
                self.metis_project = None
        return self.metis_project

    def get_supervisor_for_student(self, student_email: str, sparta_internship_id: int) -> str:
        """Get the supervisor email for a student from Metis database.

        First tries to find the supervisor from the student's internship in Metis.
        Falls back to "-" if not found.

        :param student_email: The student's email address.
        :param sparta_internship_id: The SPARTA internship ID to match with Metis.
        :returns: The supervisor's email or "-" if not found.
        """
        # Check cache first
        cache_key = f"{student_email}:{sparta_internship_id}"
        if cache_key in self._supervisor_cache:
            return self._supervisor_cache[cache_key]

        result = "-"

        try:
            project = self.get_metis_project()
            if not project:
                self._supervisor_cache[cache_key] = result
                return result

            # Find the student in Metis
            student = Student.objects.filter(user__email__iexact=student_email, project=project).first()

            if not student:
                self._supervisor_cache[cache_key] = result
                return result

            # Find the internship by SPARTA ID tag
            sparta_tag = f"sparta.id:{sparta_internship_id}"
            internship = Internship.objects.filter(
                student=student, project=project, tags__contains=[sparta_tag]
            ).first()

            if not internship:
                self._supervisor_cache[cache_key] = result
                return result

            # Get the primary supervisor, or first supervisor if no primary
            primary_supervisor = internship.supervisors.filter(is_primary=True).first()  # type: ignore
            if primary_supervisor:
                result = primary_supervisor.user.email
            else:
                # Get any supervisor
                any_supervisor = internship.supervisors.first()  # type: ignore
                if any_supervisor:
                    result = any_supervisor.user.email

        except Exception as e:
            logger.error(f"Error getting supervisor for {student_email}: {e}")

        self._supervisor_cache[cache_key] = result
        return result

    def get_sheets(self) -> list[ExcelSheet]:
        """Generate an Excel file with all periods of a project."""
        sheets = []

        columns = [
            "evaluatie_id",
            "student",
            "email",
            "begeleider",
            "stageplaats",
            "periode",
            "discipline",
            "start",
            "einde",
            "score_stageverslag",
            "score_sparta",
            "updated_by",
            "updated_at",
        ]

        rows = []
        processed_evaluation_ids = set()

        # Cache for email mappings to avoid repeated function calls
        email_cache = {}

        try:
            # First check if SPARTA database connection is working
            if not self.deamon.check_sparta_connection():
                logger.error(f"SPARTA database connection is not working for REVAKI {self.year}")
                return self._create_fallback_sheet(columns)

            # Use optimized query method from Lacedeamon with retry logic
            internships = self.deamon.get_internships_with_evaluations_retry(max_retries=3)

            # Check if we have any internships - if not, this might be a connection issue
            if not internships.exists():
                logger.warning(
                    f"No internships found for REVAKI {self.year}. This might indicate a database connection issue."
                )
                # Create a minimal fallback sheet to prevent Excel error
                return self._create_fallback_sheet(columns)

            # Log the number of internships found for debugging
            internship_count = internships.count()
            logger.info(f"Processing {internship_count} internships for REVAKI {self.year}")

            # Fetch all evaluations for all internships in bulk to avoid N+1 queries
            internships_list = list(internships)
            evaluations_dict = self.deamon.get_evaluations_for_internships(internships_list)

            for internship in internships_list:
                # Get evaluations for this specific internship from the bulk-fetched dict
                internship_key = (
                    internship.project.id,
                    internship.period.id,
                    internship.student.id,
                    internship.place.id,
                )
                evaluations = evaluations_dict.get(internship_key, [])

                for evaluation in evaluations:
                    if evaluation.id in processed_evaluation_ids:
                        # for some reason there are duplicated internships on SPARTA
                        continue

                    try:
                        contacts = evaluation.updated_by.contacts.all() if evaluation.updated_by else None

                        # Get supervisor from Metis database (cached)
                        student_email = internship.student.email
                        if student_email not in email_cache:
                            email_cache[student_email] = self.get_supervisor_for_student(student_email, internship.id)
                        begeleider = email_cache[student_email]

                        # Optimize points lookup - use prefetched data
                        points = None
                        for item in evaluation.items.all():  # type: ignore
                            if hasattr(item, "points") and item.points and item.points > 0:
                                points = item.points
                                break

                        rows.append(
                            {
                                "evaluatie_id": evaluation.id,
                                "student": internship.student.name,
                                "email": internship.student.email,
                                "begeleider": begeleider,  # Use cached value
                                "stageplaats": internship.place.code,
                                "periode": internship.period.name,
                                "discipline": internship.discipline.name,
                                "start": str(internship.start_date),
                                "einde": str(internship.end_date),
                                "score_stageverslag": points or None,
                                "score_sparta": evaluation.alternative_result,
                                "updated_by": (
                                    contacts.first().name
                                    if contacts and contacts.exists()
                                    else evaluation.updated_by.name
                                    if evaluation.updated_by
                                    else ""
                                ),
                                "updated_at": str(evaluation.updated_at),
                            }
                        )

                        processed_evaluation_ids.add(evaluation.id)

                    except (DatabaseError, OperationalError) as e:
                        logger.error(f"Database error processing evaluation {evaluation.id}: {e}")
                        continue
                    except Exception as e:
                        logger.error(f"Unexpected error processing evaluation {evaluation.id}: {e}")
                        continue

        except (DatabaseError, OperationalError) as e:
            logger.error(f"Database connection error while fetching internships: {e}")
            return self._create_fallback_sheet(columns)
        except Exception as e:
            logger.error(f"Unexpected error while generating Excel: {e}")
            return self._create_fallback_sheet(columns)

        # Check if we have any data
        if not rows:
            logger.warning(f"No evaluation data found for REVAKI {self.year}")
            return self._create_fallback_sheet(columns)

        # Create DataFrame
        data: dict[str, list] = {col: [] for col in columns}
        for row in rows:
            for col in columns:
                data[col].append(row.get(col))

        df = pl.DataFrame(data)

        logger.info(f"Successfully created Excel with {len(rows)} evaluations")
        sheets.append(ExcelSheet(name="EVALUATIONS", df=df))

        return sheets

    def _create_fallback_sheet(self, columns: list[str]) -> list[ExcelSheet]:
        """Create a fallback sheet when no data is available or there's a connection error."""
        fallback_row: dict[str, str] = {col: "" for col in columns}
        fallback_row["evaluatie_id"] = "NO_DATA"
        fallback_row["student"] = "No data available"
        fallback_row["updated_by"] = "Database connection issue or no data found"

        data: dict[str, list] = {col: [fallback_row[col]] for col in columns}
        df = pl.DataFrame(data)

        logger.info("Created fallback Excel sheet due to missing data or connection issues")
        return [ExcelSheet(name="EVALUATIONS", df=df)]
