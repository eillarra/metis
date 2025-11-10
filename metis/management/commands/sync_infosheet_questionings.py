from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from django.utils import timezone

from metis.models import FormResponse, InfoSheet, Place, Questioning, Student


class Command(BaseCommand):
    """Sync info sheets with active questionings.

    When a questioning of type project_place_information or student_information is active,
    this command ensures that FormResponses are created/updated for all entities that have
    an info sheet.
    """

    help = "Sync info sheets with active questionings"

    def add_arguments(self, parser):
        """Add command arguments."""
        parser.add_argument(
            "--questioning-id",
            type=int,
            help="Specific questioning ID to sync (optional)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be synced without actually syncing",
        )

    def handle(self, *args, **options):
        """Execute the command."""
        dry_run = options["dry_run"]
        questioning_id = options.get("questioning_id")

        self.stdout.write(self.style.SUCCESS("Starting info sheet sync..."))
        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN MODE - No changes will be made"))

        # Get questionings to process
        if questioning_id:
            questionings = Questioning.objects.filter(id=questioning_id)
            if not questionings.exists():
                self.stdout.write(self.style.ERROR(f"Questioning {questioning_id} not found"))
                return
        else:
            questionings = Questioning.objects.filter(
                type__in=[Questioning.PROJECT_PLACE_INFORMATION, Questioning.STUDENT_INFORMATION],
                start_at__lte=timezone.localtime(),
                end_at__gte=timezone.localtime(),
            )

        if not questionings.exists():
            self.stdout.write(self.style.WARNING("No active info sheet questionings found"))
            return

        synced_count = 0
        created_count = 0
        updated_count = 0
        skipped_count = 0

        for questioning in questionings:
            self.stdout.write(f"\nProcessing questioning #{questioning.id}: {questioning}")
            self.stdout.write(f"  Type: {questioning.type}")
            self.stdout.write(f"  Period: {questioning.start_at.date()} to {questioning.end_at.date()}")

            if questioning.type == Questioning.PROJECT_PLACE_INFORMATION:
                results = self._sync_place_info_sheets(questioning, dry_run)
            elif questioning.type == Questioning.STUDENT_INFORMATION:
                results = self._sync_student_info_sheets(questioning, dry_run)
            else:
                self.stdout.write(self.style.WARNING("  Skipping - not an info sheet questioning type"))
                continue

            synced_count += results["synced"]
            created_count += results["created"]
            updated_count += results["updated"]
            skipped_count += results["skipped"]

        self.stdout.write(self.style.SUCCESS(f"\n{'[DRY RUN] ' if dry_run else ''}Summary:"))
        self.stdout.write(f"  Total synced: {synced_count}")
        self.stdout.write(f"  Created: {created_count}")
        self.stdout.write(f"  Updated: {updated_count}")
        self.stdout.write(f"  Skipped (no info sheet): {skipped_count}")

    def _sync_place_info_sheets(self, questioning: Questioning, dry_run: bool) -> dict:
        """Sync place info sheets with questioning.

        :param questioning: The questioning to sync.
        :param dry_run: If True, don't actually create/update records.
        :returns: Dictionary with sync statistics.
        """
        synced = 0
        created = 0
        updated = 0
        skipped = 0

        target_project_places = questioning.get_target_group()
        self.stdout.write(f"  Target project places: {target_project_places.count()}")

        for project_place in target_project_places.select_related("place"):
            place = project_place.place

            # Get the latest info sheet for this place that was updated after questioning started
            info_sheet = (
                InfoSheet.objects.filter(
                    content_type=ContentType.objects.get_for_model(Place),
                    object_id=place.id,
                    updated_at__gte=questioning.start_at,
                )
                .order_by("-version")
                .first()
            )

            if not info_sheet:
                self.stdout.write(
                    f"    - {place.name}: No info sheet updated since questioning opened "
                    f"({questioning.start_at.date()})"
                )
                skipped += 1
                continue

            # Check if FormResponse exists
            existing_response = FormResponse.objects.filter(
                content_type=ContentType.objects.get_for_model(project_place),
                object_id=project_place.pk,
                questioning=questioning,
            ).first()

            if existing_response:
                if existing_response.data == info_sheet.data:
                    self.stdout.write(f"    - {place.name}: Already synced (up to date)")
                else:
                    self.stdout.write(
                        f"    - {place.name}: Would update FormResponse (data changed, "
                        f"last updated: {info_sheet.updated_at})"
                        if dry_run
                        else f"    - {place.name}: Updated FormResponse"
                    )
                    if not dry_run:
                        existing_response.data = info_sheet.data
                        existing_response.updated_by = info_sheet.updated_by
                        existing_response.save()
                    updated += 1
            else:
                self.stdout.write(
                    f"    - {place.name}: Would create FormResponse (info sheet updated: {info_sheet.updated_at})"
                    if dry_run
                    else f"    - {place.name}: Created FormResponse"
                )
                if not dry_run:
                    FormResponse.objects.create(
                        content_type=ContentType.objects.get_for_model(project_place),
                        object_id=project_place.pk,
                        questioning=questioning,
                        data=info_sheet.data,
                        created_at=info_sheet.updated_at,
                        updated_at=info_sheet.updated_at,
                        updated_by=info_sheet.updated_by,
                    )
                created += 1

            synced += 1

        return {"synced": synced, "created": created, "updated": updated, "skipped": skipped}

    def _sync_student_info_sheets(self, questioning: Questioning, dry_run: bool) -> dict:
        """Sync student info sheets with questioning.

        :param questioning: The questioning to sync.
        :param dry_run: If True, don't actually create/update records.
        :returns: Dictionary with sync statistics.
        """
        synced = 0
        created = 0
        updated = 0
        skipped = 0

        target_students = questioning.get_target_group()
        self.stdout.write(f"  Target students: {target_students.count()}")

        for student in target_students.select_related("user"):
            # Get the latest info sheet for this student that was updated after questioning started
            info_sheet = (
                InfoSheet.objects.filter(
                    content_type=ContentType.objects.get_for_model(Student),
                    object_id=student.id,
                    updated_at__gte=questioning.start_at,
                )
                .order_by("-version")
                .first()
            )

            if not info_sheet:
                self.stdout.write(
                    f"    - {student.user.name}: No info sheet updated since questioning opened "
                    f"({questioning.start_at.date()})"
                )
                skipped += 1
                continue

            # Check if FormResponse exists
            existing_response = FormResponse.objects.filter(
                content_type=ContentType.objects.get_for_model(student),
                object_id=student.pk,
                questioning=questioning,
            ).first()

            if existing_response:
                if existing_response.data == info_sheet.data:
                    self.stdout.write(f"    - {student.user.name}: Already synced (up to date)")
                else:
                    self.stdout.write(
                        f"    - {student.user.name}: Would update FormResponse (data changed, "
                        f"last updated: {info_sheet.updated_at})"
                        if dry_run
                        else f"    - {student.user.name}: Updated FormResponse"
                    )
                    if not dry_run:
                        existing_response.data = info_sheet.data
                        existing_response.updated_by = info_sheet.updated_by
                        existing_response.save()
                    updated += 1
            else:
                msg = (
                    f"    - {student.user.name}: Would create FormResponse "
                    f"(info sheet updated: {info_sheet.updated_at})"
                    if dry_run
                    else f"    - {student.user.name}: Created FormResponse"
                )
                self.stdout.write(msg)
                if not dry_run:
                    FormResponse.objects.create(
                        content_type=ContentType.objects.get_for_model(student),
                        object_id=student.pk,
                        questioning=questioning,
                        data=info_sheet.data,
                        created_at=info_sheet.updated_at,
                        updated_at=info_sheet.updated_at,
                        updated_by=info_sheet.updated_by,
                    )
                created += 1

            synced += 1

        return {"synced": synced, "created": created, "updated": updated, "skipped": skipped}
