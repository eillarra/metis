"""Management command to import internship data from planner Excel file."""

from typing import Any

import pandas as pd
from django.core.management.base import BaseCommand, CommandError

from metis.models import Discipline, Internship, Period, Project, ProjectPlace, Student, Track


class Command(BaseCommand):
    """Import internship assignments from planner Excel file."""

    help = "Import internship assignments from a planner Excel file"

    def add_arguments(self, parser: Any) -> None:
        """Add command arguments."""
        parser.add_argument(
            "file_path",
            type=str,
            help="Path to the Excel file with planner data",
        )
        parser.add_argument(
            "--project-id",
            type=int,
            required=True,
            help="Project ID to assign internships to",
        )
        parser.add_argument(
            "--period-id",
            type=int,
            required=True,
            help="Period ID to assign internships to",
        )
        parser.add_argument(
            "--track-id",
            type=int,
            help="Track ID to assign to internships (optional)",
        )
        parser.add_argument(
            "--discipline-id",
            type=int,
            help="Discipline ID to assign to internships (optional)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate without creating internships",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        """Handle the command."""
        file_path = options["file_path"]
        project_id = options["project_id"]
        period_id = options["period_id"]
        track_id = options.get("track_id")
        discipline_id = options.get("discipline_id")
        dry_run = options["dry_run"]

        try:
            df = pd.read_excel(file_path)
        except FileNotFoundError as e:
            raise CommandError(f"File not found: {file_path}") from e
        except Exception as e:
            raise CommandError(f"Error reading Excel file: {e}") from e

        try:
            project = Project.objects.get(id=project_id)
            period = Period.objects.get(id=period_id, project_id=project_id)
        except Project.DoesNotExist as e:
            raise CommandError(f"Project {project_id} not found") from e
        except Period.DoesNotExist as e:
            raise CommandError(f"Period {period_id} not found in project {project_id}") from e

        track = None
        discipline = None

        if track_id:
            try:
                track = Track.objects.get(id=track_id)
            except Track.DoesNotExist as e:
                raise CommandError(f"Track {track_id} not found") from e

        if discipline_id:
            try:
                discipline = Discipline.objects.get(id=discipline_id)
            except Discipline.DoesNotExist as e:
                raise CommandError(f"Discipline {discipline_id} not found") from e

        self.stdout.write(self.style.SUCCESS(f"\n{'=' * 80}"))
        self.stdout.write(self.style.SUCCESS("PLANNER DATA VALIDATION & IMPORT"))
        self.stdout.write(self.style.SUCCESS(f"{'=' * 80}\n"))

        self.stdout.write(f"File: {file_path}")
        self.stdout.write(f"Project: {project.name} (ID: {project_id})")
        self.stdout.write(f"Period: {period.full_name} (ID: {period_id})")
        self.stdout.write(f"Period dates: {period.start_date} - {period.end_date}")
        if track:
            self.stdout.write(f"Track: {track.name} (ID: {track_id})")
        if discipline:
            self.stdout.write(f"Discipline: {discipline.name} (ID: {discipline_id})")
        self.stdout.write("")

        # Validate data
        results = {
            "valid": [],
            "student_not_found": [],
            "place_not_found": [],
            "already_exists": [],
        }

        for row_num, (_, row) in enumerate(df.iterrows(), start=1):
            student_id = row.get("student_id")
            student_name = row["student"]
            place_name = row["place"]
            top = row.get("top")
            preassigned = row.get("preassigned", False)

            # Try to get project_place_id from Excel if available
            project_place_id = None
            if "project_place_id" in df.columns and pd.notna(row.get("project_place_id")):
                project_place_id = int(row["project_place_id"])

            # Check if student exists in project
            student = None
            if student_id and pd.notna(student_id):
                try:
                    student = Student.objects.get(id=student_id, project_id=project_id)
                except Student.DoesNotExist:
                    pass

            if not student and student_name and isinstance(student_name, str):
                parts = student_name.split(",")
                if len(parts) >= 2:
                    last_name = parts[0].strip()
                    first_name = " ".join(part.strip() for part in parts[1:])
                    matches = Student.objects.filter(
                        project_id=project_id,
                        user__last_name__iexact=last_name,
                        user__first_name__iexact=first_name,
                    )
                    if matches.count() == 1:
                        student = matches.first()
                        student_id = student.id

            if not student:
                results["student_not_found"].append(
                    {
                        "row": row_num,
                        "student_id": student_id,
                        "name": student_name,
                        "place": place_name,
                    }
                )
                continue

            # Check if place exists
            try:
                if project_place_id:
                    project_place = ProjectPlace.objects.get(id=project_place_id, project_id=project_id)
                else:
                    project_place = ProjectPlace.objects.get(project_id=project_id, place__name=place_name)
            except ProjectPlace.DoesNotExist:
                # Try loose match
                candidates = ProjectPlace.objects.filter(project_id=project_id, place__name__icontains=place_name)
                if candidates.count() == 1:
                    project_place = candidates.first()
                else:
                    results["place_not_found"].append(
                        {
                            "row": row_num,
                            "student_id": student_id,
                            "name": student_name,
                            "place": place_name,
                        }
                    )
                    continue

            # Check if internship already exists
            existing = Internship.objects.filter(
                project_id=project_id,
                period_id=period_id,
                student_id=student_id,
            )

            if existing.exists():
                results["already_exists"].append(
                    {
                        "row": row_num,
                        "student_id": student_id,
                        "name": student_name,
                        "place": place_name,
                    }
                )
            else:
                results["valid"].append(
                    {
                        "row": row_num,
                        "student_id": student_id,
                        "name": student_name,
                        "place_name": place_name,
                        "project_place": project_place,
                        "student": student,
                        "top": top,
                        "preassigned": preassigned,
                    }
                )

        # Print results
        self.stdout.write(f"Total rows: {len(df)}\n")
        self.stdout.write(f"✅ Ready to create: {len(results['valid'])}")
        self.stdout.write(f"⚠️  Already exists: {len(results['already_exists'])}")
        self.stdout.write(f"❌ Student not found: {len(results['student_not_found'])}")
        self.stdout.write(f"❌ Place not found: {len(results['place_not_found'])}\n")

        if results["student_not_found"]:
            self.stdout.write(self.style.WARNING(f"Students not found ({len(results['student_not_found'])}):"))
            for item in results["student_not_found"][:5]:
                self.stdout.write(f"  Row {item['row']}: {item['student_id']} - {item['name']}")
            if len(results["student_not_found"]) > 5:
                self.stdout.write(f"  ... and {len(results['student_not_found']) - 5} more")

        if results["place_not_found"]:
            self.stdout.write(self.style.WARNING(f"Places not found ({len(results['place_not_found'])}):"))
            for item in results["place_not_found"][:5]:
                self.stdout.write(f"  Row {item['row']}: {item['place']}")
            if len(results["place_not_found"]) > 5:
                self.stdout.write(f"  ... and {len(results['place_not_found']) - 5} more")

        if results["already_exists"]:
            self.stdout.write(self.style.WARNING(f"Already exists ({len(results['already_exists'])}):"))
            for item in results["already_exists"][:5]:
                self.stdout.write(f"  Row {item['row']}: {item['student_id']} - {item['name']}")
            if len(results["already_exists"]) > 5:
                self.stdout.write(f"  ... and {len(results['already_exists']) - 5} more")

        if not results["valid"]:
            raise CommandError("No valid entries to import")

        self.stdout.write(self.style.SUCCESS(f"\n{'=' * 80}\n"))

        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN - No internships created"))
            return

        # Create internships
        self.stdout.write("Creating internships...\n")
        created_count = 0

        for item in results["valid"]:
            Internship.objects.create(
                project_id=project_id,
                period_id=period_id,
                student=item["student"],
                project_place=item["project_place"],
                start_date=period.start_date,
                end_date=period.end_date,
                status=Internship.CONCEPT,
                track=track,
                discipline=discipline,
            )
            created_count += 1
            self.stdout.write(f"✅ Row {item['row']}: {item['student_id']} - {item['name']} → {item['place_name']}")

        self.stdout.write(self.style.SUCCESS(f"\n{'=' * 80}"))
        self.stdout.write(self.style.SUCCESS(f"Created {created_count} internships"))
        self.stdout.write(self.style.SUCCESS(f"{'=' * 80}\n"))
