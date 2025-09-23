import polars as pl
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.utils.text import slugify
from django.views import View

from metis.models.stages import Project, ProjectPlaceAvailability
from metis.services.file_generator.excel_redux import DataSheet, ExcelView
from metis.services.file_generator.pdf import PdfDocument


def get_contact_sheets(project: Project) -> list[DataSheet]:
    """Get the sheets with an overview of the project contacts."""
    rows = []

    for place in project.places.all():
        for contact in place.contacts.all():
            data = {
                "place_name": place.name,
                "name": contact.user.name,
                "email": contact.user.email,
                "is_admin": contact.is_admin,
                "is_mentor": contact.is_mentor,
                "last_login": str(contact.user.last_login),
            }
            rows.append(data)

    return [(pl.DataFrame(rows), "CONTACTS")]


def get_places_sheets(project: Project) -> list[DataSheet]:
    """Get the sheets with an overview of the project places and unassigned places."""
    sheets = []
    periods = project.periods.all()  # type: ignore

    def build_place_data(place, include_periods: bool = False) -> dict:
        """Build common place data dictionary."""
        admins = [admin.user for admin in place.contacts.filter(is_admin=True)]
        data = {
            "place_name": place.name,
            "place_type": place.type.name if place.type else "-",
            "admins": ",".join([admin.name for admin in admins]),
            "admin_emails": ",".join([admin.email for admin in admins]),
        }

        if include_periods:
            for period in periods:  # type: ignore
                availability = ProjectPlaceAvailability.objects.filter(
                    project_place__place=place, period=period
                ).first()
                data[f"{period.full_name}".lower()] = availability.max if availability else 0

        data.update(
            {
                "addresses": "\n".join(place.all_addresses),
                "phone_numbers": ", ".join(place.all_phone_numbers),
                "is_flagged": place.is_flagged,
            }
        )

        return data

    assigned_rows = []
    for place in project.places.prefetch_related("contacts", "phone_numbers", "addresses").all():
        assigned_rows.append(build_place_data(place, include_periods=True))
    sheets.append((pl.DataFrame(assigned_rows), "Places"))

    unassigned_rows = []
    assigned_place_ids = project.places.values_list("id", flat=True)
    unassigned_places = (
        project.education.places.exclude(id__in=assigned_place_ids)
        .prefetch_related("contacts", "phone_numbers", "addresses")
        .all()
    )

    for place in unassigned_places:
        unassigned_rows.append(build_place_data(place, include_periods=False))

    sheets.append((pl.DataFrame(unassigned_rows), f"Unassigned {project.name}"))

    return sheets


def get_planning_sheets(project: Project) -> list[DataSheet]:
    """Get the sheets with an overview of the project planning."""
    sheets = []

    for period in project.periods.all():  # type: ignore
        rows = []
        internships = (
            period.internships.prefetch_related(
                "discipline", "track", "place__contacts", "mentors", "student__user", "timesheets"
            )
            .order_by("student__user__last_name", "student__user__first_name")
            .all()
        )

        for internship in internships:
            admins = (
                [admin.user for admin in internship.place.contacts.filter(is_admin=True)] if internship.place else []
            )
            mentors = [mentor.user for mentor in internship.mentors.all()]

            data = {
                "student_number": str(internship.student.number or "-") if internship.student else "-",
                "student_name": internship.student.reverse_name if internship.student else "-",
                "student_email": internship.student.user.email if internship.student else "-",
                "period": period.full_name,
                "track": internship.track.name if internship.track else "-",
                "status": internship.status,
                "discipline": internship.discipline.name if internship.discipline else "-",
                "start_date": internship.start_date or None,
                "end_date": internship.end_date or None,
                "place_name": internship.place.name if internship.place else "-",
                "total_hours": internship.total_hm if internship.total_hm else "-",
                "final_score": internship.final_score if internship.final_score else None,
                "admins": ",".join(admin.name for admin in admins),
                "admin_emails": ",".join(admin.email for admin in admins),
                "mentors": ", ".join(mentor.name for mentor in mentors),
                "mentor_emails": ", ".join(mentor.email for mentor in mentors),
            }

            rows.append(data)

        sheets.append((pl.DataFrame(rows), slugify(period.full_name).upper()))

    return sheets


class ProjectExcelView(ExcelView):
    """Generate an Excel file with an overview of the project places."""

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        """Check if the user can access the project data."""
        if not self.get_object().can_be_managed_by(request.user):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_object(self) -> Project:
        """Get the project."""
        if not hasattr(self, "object"):
            self.object = get_object_or_404(Project, id=self.kwargs.get("project_id"))
        return self.object

    def get_filename(self) -> str:
        """Get the filename of the Excel file, without extension."""
        filename = "_".join(
            [
                "metis",
                self.get_object().education.code,
                self.get_object().name,
                self.kwargs.get("file_code", ""),
            ]
        )
        return slugify(filename)

    def get_sheets(self) -> list[DataSheet]:
        """Get the sheets of the Excel file.

        :raises NotImplementedError: If the file code is not implemented.
        """
        try:
            return {
                "contacts": get_contact_sheets,
                "places": get_places_sheets,
                "planning": get_planning_sheets,
            }[self.kwargs.get("file_code")](self.get_object())
        except KeyError as exc:
            raise NotImplementedError from exc


class ProjectPdfBaseView(View):
    """Project PDF view."""

    def get_object(self, queryset=None) -> Project:
        """Get the project."""
        if not hasattr(self, "object"):
            self.object = get_object_or_404(Project, uuid=self.kwargs.get("uuid"))
        return self.object

    def get_template_name(self) -> str:
        """Get the template name."""
        code = self.kwargs.get("template_code")
        return f"pdfs/project_{code}.html"

    def get(self, request, *args, **kwargs):
        """Get a response with a PDF file for the project."""
        context = {"project": self.get_object()}
        pdf = PdfDocument(request, self.get_template_name(), context)
        return pdf.response


class ProjectPdfSecretView(ProjectPdfBaseView):
    """Project PDF view, accessed using a secret link."""

    def dispatch(self, request, *args, **kwargs):  # noqa: D102
        if self.get_object().secret != kwargs.get("secret"):
            messages.error(request, "You don't have access to this document.")
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
