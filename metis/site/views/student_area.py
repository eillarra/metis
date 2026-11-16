import logging
from typing import TYPE_CHECKING

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic.base import RedirectView, View

from metis.api.serializers import (
    AuthStudentSerializer,
    AuthUserSerializer,
    DocumentTypeSerializer,
    EducationTinySerializer,
    FileSerializer,
    InternshipFullInertiaSerializer,
    InternshipHistorySerializer,
    ProjectTinySerializer,
    QuestioningTinySerializer,
    TextEntrySerializer,
)
from metis.models import Education, Internship, Project, Questioning
from metis.services.file_generator.pdf import PdfView

from .inertia import InertiaView


logger = logging.getLogger(__name__)


if TYPE_CHECKING:
    from django.db.models.query import QuerySet

    from metis.models.stages.students import Student
    from metis.models.users import User


class StudentAreaFirewallMixin(View):
    """Mixin to check if the user has the necessary permissions to access this page."""

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):  # noqa: D102
        if not self.has_access(request.user):
            messages.error(
                request,
                "You don't have the necessary permissions to access this page.",
            )
            raise PermissionDenied

        return super().dispatch(request, *args, **kwargs)

    def has_access(self, user: User) -> bool:
        """Return whether the user may access the student area of this education.

        :param user: The user to check.
        :returns: Whether the user is a student of the education.
        """
        return self.get_student_set(user).exists()

    def get_education(self) -> Education:
        """Get the education."""
        if not hasattr(self, "education"):
            self.education = get_object_or_404(Education, code=self.kwargs.get("education_code"))
        return self.education

    def get_student_set(self, user: User) -> QuerySet[Student]:
        """Get the student set for the user."""
        if not hasattr(self, "student_set"):
            self.student_set = user.student_set.filter(project__education=self.get_education())
        return self.student_set

    def get_project_ids(self, user) -> list[int]:
        """Get the project IDs for the student set."""
        if not hasattr(self, "project_ids"):
            self.project_ids = list(self.get_student_set(user).values_list("project_id", flat=True))
        return self.project_ids


class StudentAreaRedirectView(StudentAreaFirewallMixin, RedirectView):
    """Redirect to the latest student area."""

    def get_redirect_url(self, *args, **kwargs):
        """Get the redirect URL."""
        last_project = self.student_set.first().project
        return reverse("student_area", args=[self.kwargs.get("education_code"), last_project.id])


class StudentAreaView(StudentAreaFirewallMixin, InertiaView):
    """Page for the student area."""

    vue_entry_point = "apps/studentArea/main.ts"

    def has_access(self, user: User) -> bool:
        """Return whether the user is a student of this project.

        :param user: The user to check.
        :returns: Whether the user is a student of the project.
        """
        return self.get_student_set(user).filter(project_id=self.kwargs.get("project_id")).exists()

    def get_props(self, request, *args, **kwargs):
        """Get the props for the Vue app."""
        project_id = self.kwargs.get("project_id")
        project = Project.objects.get(id=project_id)
        projects = Project.objects.filter(id__in=self.get_project_ids(request.user))
        education_configuration = self.get_education().configuration

        # get internships

        internships = Internship.objects.filter(
            student__user=request.user,
            project=project,
            status=Internship.DEFINITIVE,
        )

        if not (
            education_configuration["require_introductory_interview"]
            or education_configuration["student_sees_non_approved_internships"]
        ):
            internships = internships.filter(is_approved=True)

        # get questionings
        # If user has multiple blocks, get questionings for all their blocks

        questioning_target_groups = ["students"]

        if internships.exists():
            questioning_target_groups.append("students_with_internship")

        user_blocks = (
            self.get_student_set(request.user)
            .filter(project_id=self.kwargs.get("project_id"))
            .values_list("block_id", flat=True)
        )

        questionings = project.questionings.filter(  # type: ignore
            target_group__in=questioning_target_groups, period__program_internship__block_id__in=user_blocks
        ).select_related("period", "project__education", "updated_by")

        # props

        # Get student records for this user in the current project
        # Used for both serialization and internship history lookup
        current_project_students = self.get_student_set(request.user).filter(project_id=project_id)

        base = {
            "user": AuthUserSerializer(request.user, context={"request": request}).data,
            "education": EducationTinySerializer(self.get_education()).data,
            "files": FileSerializer(project.get_latest_files("student"), many=True, context={"request": request}).data,
            "projects": ProjectTinySerializer(projects, many=True, context={"request": request}).data,
            "project": ProjectTinySerializer(project, context={"request": request}).data,
            "project_texts": TextEntrySerializer(project.required_texts, many=True, context={"request": request}).data,
            "project_document_types": DocumentTypeSerializer(project.document_types, many=True).data,  # type: ignore
            # Only send students for projects the user has access to, ordered by block position for consistency
            "students": AuthStudentSerializer(
                self.get_student_set(request.user)
                .filter(project_id__in=self.get_project_ids(request.user))
                .order_by("project_id", "block__position"),
                many=True,
                context={"request": request},
            ).data,
            "internships": InternshipFullInertiaSerializer(internships, many=True, context={"request": request}).data,
            "questionings": QuestioningTinySerializer(questionings, many=True, context={"request": request}).data,
        }

        # Get internship history based on track
        if current_project_students.exists():
            student_track = current_project_students.first().track

            if student_track:
                internship_history = Internship.objects.filter(
                    student__user=request.user, student__track=student_track, status=Internship.DEFINITIVE
                ).order_by("start_date")
            else:
                internship_history = Internship.objects.filter(
                    student__user=request.user,
                    student__project__education=self.get_education(),
                    status=Internship.DEFINITIVE,
                ).order_by("start_date")
        else:
            internship_history = Internship.objects.none()

        base["internship_history"] = InternshipHistorySerializer(
            internship_history, many=True, context={"request": request}
        ).data

        # --------------
        # TOPS skip-lists
        # --------------

        place_ids: list[int] = []
        discipline_ids: list[int] = []

        if self.get_education().configuration.get("populate_tops_skip_lists", True):
            try:
                place_ids = list(
                    Internship.objects.filter(status=Internship.DEFINITIVE, student__in=self.student_set).values_list(
                        "project_place__place_id", flat=True
                    )
                )
                discipline_ids = list(
                    Internship.objects.filter(status=Internship.DEFINITIVE, student__in=self.student_set).values_list(
                        "discipline_id", flat=True
                    )
                )
            except Exception:
                logger.exception("Failed to populate TOPS skip-lists for education %s", self.get_education().code)

        temp_props = {
            "required_texts": TextEntrySerializer(project.required_texts, many=True, context={"request": request}).data,
            "place_ids": place_ids,
            "discipline_ids": discipline_ids,
            "skip_place_ids": place_ids,  # remove `place_ids` sometime
        }
        # --------------
        # --------------

        return {**base, **temp_props}

    def get_page_title(self, request, *args, **kwargs) -> str:
        """Get the page title."""
        return f"{self.get_education().short_name} - Stages"

    @method_decorator(never_cache)
    def get(self, request, *args, **kwargs):
        """Serve the page."""
        return super().get(request, *args, **kwargs)


class StudentProposeInternshipPlaceView(StudentAreaFirewallMixin, InertiaView):
    """Page to propose an internship place (when status is PREPLANNING)."""

    vue_entry_point = "apps/studentProposePlace/main.ts"

    def get_props(self, request, *args, **kwargs):
        """Get the props for the Vue app."""
        return {
            "education": EducationTinySerializer(self.get_education()).data,
        }


# TODO: refactor thsi view with a more generic solution, integrated with documents


class StudentAreaProjectPlacesPdfView(StudentAreaFirewallMixin, PdfView):
    """View to generate a PDF with the project places."""

    template_name = "pdfs/questioning.html"

    def has_access(self, user: User) -> bool:
        """Return whether the user may open the places PDF.

        Education office members may open it too, so they can preview what students see.

        :param user: The user to check.
        :returns: Whether the user is a student of the education or manages it.
        """
        return self.get_education().can_be_managed_by(user) or super().has_access(user)

    def get_object(self, queryset=None) -> Questioning:
        """Get the questioning object."""
        if not hasattr(self, "object"):
            self.object = get_object_or_404(
                Questioning.objects.prefetch_related("responses__content_object__place", "responses__created_by"),
                period_id=self.kwargs.get("period_id"),
                type="project_place_information",
                project__education=self.get_education(),
            )
        return self.object

    def get_context_data(self, **kwargs) -> dict:
        """Generate the PDF."""
        return {"questioning": self.get_object()}
