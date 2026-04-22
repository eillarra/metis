from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from metis.models import (
    Discipline,
    Evaluation,
    EvaluationForm,
    Internship,
    Place,
    Project,
    ProjectPlace,
    Student,
    Supervisor,
    User,
    find_user_by_email,
)
from metis.services.sparta import Lacedeamon
from metis.services.sparta.models import (
    SpartaDiscipline,
    SpartaEvaluationForm,
    SpartaInternship,
    SpartaMonitor,
    SpartaPlace,
    SpartaStudent,
)


class RevakiSyncLogger:
    """Logger for tracking REVAKI sync operations and errors."""

    def __init__(self, log_file_path: str = "revaki-errors.md"):
        """Initialize the logger with a file path.

        :param log_file_path: Path to the log file relative to project root.
        """
        self.log_file_path = Path(settings.BASE_DIR) / log_file_path
        self.errors = []
        self.warnings = []
        self.info_messages = []
        self.current_year = None

    def set_year(self, year: int | None) -> None:
        """Set the current year being processed.

        :param year: The year to set, or None for operations not tied to a specific year.
        """
        self.current_year = year

    def info(self, message: str) -> None:
        """Log an info message.

        :param message: The message to log.
        """
        self.info_messages.append((self.current_year, message))
        print(message)

    def warning(self, message: str) -> None:
        """Log a warning message.

        :param message: The warning message to log.
        """
        self.warnings.append((self.current_year, message))
        print(message)

    def error(self, message: str) -> None:
        """Log an error message.

        :param message: The error message to log.
        """
        self.errors.append((self.current_year, message))
        print(message)

    def save_to_file(self) -> None:
        """Save all errors and warnings to the log file."""
        if not self.errors and not self.warnings:
            self.info("  ✓ No errors or warnings to save")
            return

        # Read existing content if file exists
        existing_content = ""
        if self.log_file_path.exists():
            existing_content = self.log_file_path.read_text()

        # Prepare new content
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        new_content = f"\n\n{'=' * 80}\n"
        new_content += f"Sync run: {timestamp}\n"
        new_content += f"{'=' * 80}\n\n"

        # Group errors and warnings by year
        all_entries = self.errors + self.warnings
        years = sorted(set([year for year, _ in all_entries if year is not None]))

        # Add year-specific entries
        for year in years:
            new_content += f"\n{year}\n{'=' * len(str(year))}\n\n"

            year_errors = [msg for y, msg in self.errors if y == year]
            year_warnings = [msg for y, msg in self.warnings if y == year]

            if year_errors:
                new_content += "Errors:\n"
                for error in year_errors:
                    new_content += f"  - {error}\n"
                new_content += "\n"

            if year_warnings:
                new_content += "Warnings:\n"
                for warning in year_warnings:
                    new_content += f"  - {warning}\n"
                new_content += "\n"

        # Add entries not tied to a specific year
        general_errors = [msg for y, msg in self.errors if y is None]
        general_warnings = [msg for y, msg in self.warnings if y is None]

        if general_errors or general_warnings:
            new_content += "\nGeneral\n=======\n\n"

            if general_errors:
                new_content += "Errors:\n"
                for error in general_errors:
                    new_content += f"  - {error}\n"
                new_content += "\n"

            if general_warnings:
                new_content += "Warnings:\n"
                for warning in general_warnings:
                    new_content += f"  - {warning}\n"
                new_content += "\n"

        # Write to file
        self.log_file_path.write_text(existing_content + new_content)

        error_count = len(self.errors)
        warning_count = len(self.warnings)
        self.info(f"  ✓ Saved {error_count} error(s) and {warning_count} warning(s) to {self.log_file_path}")


class Command(BaseCommand):
    """Command used to migrate REVAKI data from SPARTA to Metis.

    :usage:
    >>> ./run python manage.py revaki
    >>> ./run python manage.py revaki --year 2025
    """

    education_code = "revaki"
    metis_project: Project
    logger: RevakiSyncLogger
    supervisor_user_cache: dict[str, User]  # Cache supervisor users by email

    metis_block_ids = {
        "Ba3": 15,
        "Ma1": 16,
        "Ma2": 17,
    }
    metis_bot = User.objects.get(username="metis")

    def add_arguments(self, parser):
        """Add custom arguments to the command."""
        parser.add_argument(
            "--year",
            type=int,
            help="Year to use for the migration.",
        )

    def handle(self, *args, **options):
        """Connect with SPARTA database and sync data for REVAKI education.

        If --year is provided, syncs only that year.
        Otherwise, syncs all years that have projects in Metis.
        Also creates/updates the list of supervisors for all REVAKI projects.
        """
        if settings.ENV == "production":
            print("This command is not allowed in production.")
            return

        self.logger = RevakiSyncLogger()

        year = options.get("year")

        if year:
            years_to_sync = [year]
        else:
            # Get all REVAKI project years from the name field (which contains the year)
            years_to_sync = []
            for project in Project.objects.filter(education__code=self.education_code).order_by("name"):
                try:
                    # Assume the name field contains the year (e.g., "2024", "2025")
                    year_value = int(project.name)
                    years_to_sync.append(year_value)
                except ValueError, TypeError:
                    self.logger.warning(f"Could not extract year from project name: {project.name}")
                    continue

        self.logger.info(f"Syncing REVAKI data for years: {years_to_sync}")

        for year in years_to_sync:
            self.logger.info(f"\n{'=' * 60}")
            self.logger.info(f"Processing year {year}")
            self.logger.info(f"{'=' * 60}\n")
            self._sync_year(year)

        # Save errors to file
        self.logger.info(f"\n{'=' * 60}")
        self.logger.info("Saving logs to file")
        self.logger.info(f"{'=' * 60}\n")
        self.logger.save_to_file()

        self.logger.info(f"\n{'=' * 60}")
        self.logger.info("REVAKI sync completed successfully")
        self.logger.info(f"{'=' * 60}\n")

    def _sync_year(self, year: int) -> None:
        """Sync SPARTA data for a specific year.

        :param year: The year to sync data for.
        """
        self.logger.set_year(year)

        try:
            sparta = Lacedeamon(self.education_code, year)
        except ValueError as e:
            self.logger.error(f"Skipping year {year}: {e}")
            return

        try:
            # Projects are identified by education code and name (which contains the year)
            self.metis_project: Project = Project.objects.get(education__code=self.education_code, name=str(year))
        except Project.DoesNotExist:
            self.logger.error(f"Project not found for year {year}, skipping...")
            return

        discipline_codes = set()
        discipline_map = {}
        period_names = set()
        place_codes = set()
        place_map = {}
        student_map = {}
        student_emails = {}

        self.logger.info("Syncing disciplines...")
        for sparta_discipline in sparta.get_disciplines().all():
            code = sparta_discipline.code.split("_")[0].lower()

            if code in discipline_codes:
                discipline_map[sparta_discipline.id] = Discipline.objects.get(
                    education=self.metis_project.education, code=code
                )
                continue

            discipline = self.create_metis_discipline(sparta_discipline)
            discipline_map[sparta_discipline.id] = discipline
            discipline_codes.add(code)
        self.logger.info(f"  ✓ Synced {len(discipline_codes)} disciplines")

        self.logger.info("Syncing places...")
        for sparta_place in sparta.get_places().all():
            if sparta_place.code in place_codes:
                place_map[sparta_place.id] = ProjectPlace.objects.get(
                    project=self.metis_project, place__code=sparta_place.code
                )
                continue

            project_place = self.create_metis_place(sparta_place)
            place_map[sparta_place.id] = project_place
            place_codes.add(sparta_place.code)
        self.logger.info(f"  ✓ Synced {len(place_codes)} places")

        self.logger.info("Syncing students...")
        sparta_students_to_sync_supervisors = []

        for sparta_student in sparta.get_students().filter():
            email = sparta_student.email.lower().strip()

            if email in student_emails:
                student_map[sparta_student.id] = student_emails[email]
                # Store SPARTA student for later supervisor sync (after internships are created)
                sparta_students_to_sync_supervisors.append(sparta_student)
                continue

            students = self.create_metis_students(sparta_student)

            for student in students:
                student_emails[email] = student
                student_map[sparta_student.id] = student

            # Store SPARTA student for supervisor sync after internships are created
            sparta_students_to_sync_supervisors.append(sparta_student)

        self.logger.info(f"  ✓ Synced {len(student_emails)} students")

        self.logger.info("Syncing periods...")
        for period in sparta.get_periods().all():
            period_name = period.name.split(" - ")[0].replace("Periode ", "P")
            period_name = "Zomer" if "Zomer" in period_name else period_name
            period_names.add(period_name)
        self.logger.info(f"  ✓ Found {len(period_names)} periods")

        evaluation_form = self.create_metis_evaluation_form(1016)

        self.logger.info("Syncing internships and evaluations...")
        internships_synced = 0
        evaluations_synced = 0

        for sparta_internship in sparta.get_internships().filter(is_active=True, type=SpartaInternship.TYPE_DEFINITIVE):
            if sparta_internship.student.id not in student_map:
                self.logger.warning(f"Student not found for `{sparta_internship}`, skipping...")
                continue

            if not sparta_internship.start_date or not sparta_internship.end_date:
                self.logger.warning(f"Internship `{sparta_internship}` has partial dates, skipping...")
                continue

            try:
                sparta_place = sparta_internship.place
                if not sparta_place:
                    self.logger.warning(f"Internship `{sparta_internship}` has no place, skipping...")
                    continue
            except SpartaPlace.DoesNotExist:
                self.logger.warning(f"Place not found for `{sparta_internship}`, skipping...")
                continue

            internship = self.create_metis_internship(
                sparta_internship, student_map[sparta_internship.student.id], discipline_map, place_map
            )

            if internship:
                internships_synced += 1
                try:
                    evaluation = self.create_metis_evaluation(sparta_internship, internship, evaluation_form)
                    if evaluation:
                        evaluations_synced += 1
                except Exception as exc:
                    self.logger.error(f"sparta.id:{sparta_internship.id} => Failed to create evaluation: {exc}")

        self.logger.info(f"  ✓ Synced {internships_synced} internships and {evaluations_synced} evaluations")

        self.logger.info("Syncing student supervisors...")
        for sparta_student in sparta_students_to_sync_supervisors:
            # Fetch the Metis students fresh now that internships are created
            email = sparta_student.email.lower().strip()
            metis_students = list(Student.objects.filter(user__email__iexact=email, project=self.metis_project))
            if metis_students:
                self.sync_student_supervisors(sparta_student, metis_students)
        self.logger.info("  ✓ Synced supervisors for all students")

        self.logger.info("Updating internship tags...")
        for internship in Internship.objects.filter(project=self.metis_project):
            Internship.update_tags(internship)
        self.logger.info("  ✓ Updated tags for all internships")

    def create_metis_discipline(self, sparta_discipline: SpartaDiscipline) -> Discipline | None:
        """Create a discipline in Metis based on a SPARTA discipline."""
        discipline, _ = Discipline.objects.get_or_create(
            education=self.metis_project.education,
            name=sparta_discipline.name.split(" ")[0].title(),
            code=sparta_discipline.code.split("_")[0].lower(),
            defaults={
                "color": sparta_discipline.color,
                "created_by": self.metis_bot,
                "updated_by": self.metis_bot,
            },
        )

        return discipline

    def create_metis_place(self, sparta_place: SpartaPlace) -> ProjectPlace | None:
        """Create a place in Metis based on a SPARTA place."""
        place, _ = Place.objects.get_or_create(
            name=sparta_place.code,
            code=sparta_place.code,
            education=self.metis_project.education,
            defaults={
                "created_by": self.metis_bot,
                "updated_by": self.metis_bot,
            },
        )

        project_place, _ = ProjectPlace.objects.get_or_create(
            project=self.metis_project,
            place=place,
            defaults={
                "created_by": self.metis_bot,
                "updated_by": self.metis_bot,
            },
        )

        return project_place

    def create_metis_internship(
        self, sparta_internship: SpartaInternship, student: Student, discipline_map: dict, place_map: dict
    ) -> Internship | None:
        """Create or update an internship in Metis based on a SPARTA internship.

        Uses SPARTA ID in tags to track and update existing internships.
        """
        sparta_tag = f"sparta.id:{sparta_internship.id}"

        try:
            # First, try to find existing internship by SPARTA ID in tags
            existing_internship = Internship.objects.filter(
                project_id=self.metis_project.pk, tags__contains=[sparta_tag]
            ).first()

            if existing_internship:
                # Update existing internship with latest SPARTA data
                existing_internship.student = student  # type: ignore
                existing_internship.start_date = sparta_internship.start_date
                existing_internship.end_date = sparta_internship.end_date
                existing_internship.status = Internship.DEFINITIVE
                existing_internship.is_approved = True

                if sparta_internship.discipline and sparta_internship.discipline.id in discipline_map:
                    existing_internship.discipline = discipline_map[sparta_internship.discipline.id]

                if sparta_internship.place and sparta_internship.place.id in place_map:
                    existing_internship.project_place = place_map[sparta_internship.place.id]

                existing_internship.updated_by = self.metis_bot  # type: ignore
                existing_internship.save()

                return existing_internship

            # Create new internship if not found
            internship = Internship.objects.create(
                project_id=self.metis_project.pk,
                track_id=None,
                student=student,
                start_date=sparta_internship.start_date,
                end_date=sparta_internship.end_date,
                status=Internship.DEFINITIVE,
                is_approved=True,
                discipline=discipline_map[sparta_internship.discipline.id]
                if sparta_internship.discipline and sparta_internship.discipline.id in discipline_map
                else None,
                project_place=place_map[sparta_internship.place.id] if sparta_internship.place else None,
                tags=[sparta_tag],
                created_by=self.metis_bot,
                updated_by=self.metis_bot,
            )

            return internship

        except Exception as exc:
            error_msg = (
                f"sparta.id:{sparta_internship.id} => Failed to create/update internship "
                f"for {student} ({sparta_internship}): {exc}"
            )
            self.logger.error(error_msg)
            return None

    def create_metis_students(self, sparta_student: SpartaStudent) -> list[Student]:
        """Create a student in Metis based on a SPARTA student."""
        email = sparta_student.email.lower().strip()

        # Use find_user_by_email to check for existing user (via EmailAddress records)
        user = find_user_by_email(email)

        if not user:
            # Create user with proper EmailAddress records
            full_name = f"{sparta_student.first_name or 'Unknown'} {sparta_student.last_name or 'Unknown'}"
            user = User.create_from_name_emails(full_name, [email], register_at_ugent=False)

        blocks = []
        found = False

        for block in ["Ba3", "Ma1", "Ma2"]:
            if block.lower() in sparta_student.group.name.lower():
                blocks = [self.metis_block_ids[block]]
                found = True
                break

        if not found and "afwijkend" in sparta_student.group.name.lower():
            blocks = [self.metis_block_ids["Ba3"]]

        elif not found and "mss" in sparta_student.group.name.lower():
            blocks = [self.metis_block_ids["Ma1"], self.metis_block_ids["Ma2"]]

        if not blocks:
            self.logger.warning(f"Student {sparta_student} has no block, skipping...")
            return []

        students = []
        sparta_tag = f"sparta.id:{sparta_student.id}"

        for block_id in blocks:
            # Try to find existing student by SPARTA ID in tags
            existing_student = Student.objects.filter(
                project_id=self.metis_project.pk, tags__contains=[sparta_tag]
            ).first()

            if existing_student:
                # Update existing student data
                existing_student.user = user  # type: ignore
                existing_student.number = sparta_student.number or "00000000"
                existing_student.updated_by = self.metis_bot  # type: ignore
                # Note: block cannot be changed once created as it's part of identity
                existing_student.save()
                student = existing_student
            else:
                # Create new student
                student = Student.objects.create(
                    user=user,
                    project_id=self.metis_project.pk,
                    block_id=block_id,
                    track_id=None,
                    number=sparta_student.number or "00000000",
                    tags=[sparta_tag],
                    created_by=self.metis_bot,
                    updated_by=self.metis_bot,
                )

            students.append(student)

        return students

    def create_metis_evaluation_form(self, sparta_id: int) -> EvaluationForm:
        """Create an evaluation form in Metis based on a SPARTA evaluation form."""
        sparta_form = SpartaEvaluationForm.objects.get(id=sparta_id)
        form, _ = EvaluationForm.objects.get_or_create(
            project_id=self.metis_project.pk,
            form_definition=sparta_form.get_metis_config(),
            created_by=self.metis_bot,
            updated_by=self.metis_bot,
            defaults={
                "created_by": self.metis_bot,
                "updated_by": self.metis_bot,
            },
        )

        return form

    def create_metis_evaluation(
        self, sparta_internship: SpartaInternship, internship: Internship, form: EvaluationForm
    ) -> Evaluation | None:
        """Create or update an evaluation in Metis based on a SPARTA evaluation.

        :param sparta_internship: The SPARTA internship with evaluation data.
        :param internship: The Metis internship to link the evaluation to.
        :param form: The evaluation form to use.
        :returns: The created or updated Evaluation object, or None if no evaluation exists.
        """
        sparta_evaluation = sparta_internship.evaluation

        if not sparta_evaluation:
            return None

        evaluation, created = Evaluation.objects.get_or_create(
            form=form,
            internship=internship,
            intermediate=0,
            is_approved=True,
            defaults={
                "data": sparta_evaluation.get_metis_data(),
                "created_at": sparta_evaluation.created_at,
                "updated_at": sparta_evaluation.updated_at,
                "created_by": self.metis_bot,
                "updated_by": self.metis_bot,
            },
        )

        # Update evaluation data even if it already existed
        if not created:
            evaluation.data = sparta_evaluation.get_metis_data()
            evaluation.updated_at = sparta_evaluation.updated_at
            evaluation.updated_by = self.metis_bot  # type: ignore
            evaluation.save()

        return evaluation

    def get_or_create_supervisor_user(self, sparta_monitor: SpartaMonitor) -> User | None:
        """Get or create a Metis User for a SPARTA monitor.

        SPARTA monitor names are in "Last Name First Name" format.
        We use the last word as the first name and everything else as the last name.

        :param sparta_monitor: The SPARTA monitor to create a user for.
        :returns: The User object, or None if creation fails.
        """
        email = sparta_monitor.email.lower().strip()

        if not email:
            self.logger.warning(f"SPARTA monitor {sparta_monitor.id} ({sparta_monitor.name}) has no email, skipping")
            return None

        # Try to find existing user by email
        user = find_user_by_email(email)

        if user:
            return user

        # Parse name from "Last Name First Name" format
        # Use last word as first name, everything else as last name
        sparta_name = sparta_monitor.name.strip()
        name_parts = sparta_name.split()

        if len(name_parts) > 1:
            first_name = name_parts[-1]  # Last word is the first name
            last_name = " ".join(name_parts[:-1])  # Everything else is the last name
            full_name = f"{first_name} {last_name}"
        else:
            full_name = sparta_name

        # Create new user using the class method which properly creates EmailAddress records
        # Skip UGent tenant registration since these users are synced from SPARTA
        try:
            user = User.create_from_name_emails(full_name, [email], register_at_ugent=False)
            self.logger.info(f"  ✓ Created supervisor user: {user} ({email})")
            return user

        except Exception as exc:
            self.logger.error(f"Failed to create user for SPARTA monitor {sparta_monitor.id} ({sparta_name}): {exc}")
            return None

    def sync_student_supervisors(self, sparta_student: SpartaStudent, metis_students: list[Student]) -> None:
        """Sync supervisors from SPARTA monitors to Metis for a student's internships.

        :param sparta_student: The SPARTA student with monitor relationships.
        :param metis_students: List of Metis student objects created for this SPARTA student.
        """
        # Get all monitors for this student
        monitors = sparta_student.monitors.all()

        if not monitors:
            self.logger.warning(f"No monitors found for student {sparta_student.email}")
            return

        if not metis_students:
            self.logger.warning(f"No Metis students found for SPARTA student {sparta_student.email}")
            return

        supervisors_synced = 0
        monitor_users = []

        # First, collect all monitor users and ensure they're ProjectSupervisors
        for monitor in monitors:
            user = self.get_or_create_supervisor_user(monitor)
            if user:
                # Ensure the user is a ProjectSupervisor for this project
                from metis.models import ProjectSupervisor

                ProjectSupervisor.objects.get_or_create(
                    project=self.metis_project,
                    user=user,
                    defaults={
                        "created_by": self.metis_bot,
                        "updated_by": self.metis_bot,
                    },
                )
                monitor_users.append(user)

        if not monitor_users:
            self.logger.warning(f"No monitor users created for student {sparta_student.email}")
            return

        # Link supervisors to all internships for this student's Metis profiles
        internships_found = 0
        for metis_student in metis_students:
            for internship in metis_student.internships.all():  # type: ignore
                internships_found += 1
                # For each internship, set the first monitor as primary
                for idx, user in enumerate(monitor_users):
                    _, created = Supervisor.objects.get_or_create(
                        internship=internship,
                        user=user,
                        defaults={
                            "is_primary": idx == 0,  # First monitor is primary for this internship
                            "created_by": self.metis_bot,
                            "updated_by": self.metis_bot,
                        },
                    )

                    if created:
                        supervisors_synced += 1

        if internships_found == 0:
            self.logger.warning(
                f"No internships found for student {sparta_student.email} ({len(metis_students)} Metis student(s))"
            )

        if supervisors_synced > 0:
            self.logger.info(f"  ✓ Synced {supervisors_synced} supervisor(s) for student {sparta_student.email}")
