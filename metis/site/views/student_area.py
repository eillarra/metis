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
from metis.services.file_generator.pdf import PdfDocument

from .inertia import InertiaView


if TYPE_CHECKING:
    from django.db.models.query import QuerySet

    from metis.models.stages.students import Student


class StudentAreaFirewallMixin(View):
    """Mixin to check if the user has the necessary permissions to access this page."""

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):  # noqa: D102
        student_set = self.get_student_set(request.user)

        if not student_set.exists():  # type: ignore
            messages.error(
                request,
                "You don't have the necessary permissions to access this page.",
            )
            raise PermissionDenied

        return super().dispatch(request, *args, **kwargs)

    def get_education(self) -> Education:
        """Get the education."""
        if not hasattr(self, "education"):
            self.education = get_object_or_404(Education, code=self.kwargs.get("education_code"))
        return self.education

    def get_student_set(self, user) -> "QuerySet['Student']":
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

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):  # noqa: D102
        if not self.get_student_set(request.user).filter(project_id=self.kwargs.get("project_id")).exists():
            messages.error(
                request,
                "You don't have the necessary permissions to access this page.",
            )
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_student(self, user) -> "Student":
        """Get the student."""
        if not hasattr(self, "student"):
            self.student = self.get_student_set(user).get(project_id=self.kwargs.get("project_id"))
        return self.student

    def get_props(self, request, *args, **kwargs):
        """Get the props for the Vue app."""
        project = Project.objects.get(id=self.kwargs.get("project_id"))
        projects = Project.objects.filter(id__in=self.get_project_ids(request.user))
        student = self.get_student(request.user)
        education_configuration = self.get_education().configuration

        # get internships

        internships = Internship.objects.filter(
            student__user=request.user,
            project=project,
            status=Internship.DEFINITIVE,
        )

        if (
            education_configuration["require_introductory_interview"]
            or education_configuration["student_sees_non_approved_internships"]
        ):
            internships = internships.filter(is_approved=False)
        else:
            internships = internships.filter(is_approved=True)

        # get questionings

        questioning_target_groups = ["students"]

        if internships.exists():
            questioning_target_groups.append("students_with_internship")

        questionings = project.questionings.filter(  # type: ignore
            target_group__in=questioning_target_groups, period__program_internship__block=student.block
        )

        # props

        base = {
            "user": AuthUserSerializer(request.user, context={"request": request}).data,
            "education": EducationTinySerializer(self.get_education()).data,
            "files": FileSerializer(project.get_latest_files("student"), many=True, context={"request": request}).data,
            "projects": ProjectTinySerializer(projects, many=True, context={"request": request}).data,
            "project": ProjectTinySerializer(project, context={"request": request}).data,
            "project_texts": TextEntrySerializer(project.required_texts, many=True, context={"request": request}).data,
            "project_document_types": DocumentTypeSerializer(project.document_types, many=True).data,  # type: ignore
            "students": AuthStudentSerializer(
                self.get_student_set(request.user), many=True, context={"request": request}
            ).data,
            "internships": InternshipFullInertiaSerializer(internships, many=True, context={"request": request}).data,
            "questionings": QuestioningTinySerializer(questionings, many=True, context={"request": request}).data,
            # check if this can replace "internships" in the future, to provide better info
            "internship_history": InternshipHistorySerializer(
                student.get_internship_history(definitive_only=True), many=True, context={"request": request}
            ).data,
        }

        # --------------
        # PROVISIONAL
        # --------------

        try:
            place_ids = []
            discipline_ids = []

            if self.get_education().code != "geneeskunde":
                place_ids = list(
                    Internship.objects.filter(student__in=self.student_set).values_list(
                        "project_place__place_id", flat=True
                    )
                )
                discipline_ids = list(
                    Internship.objects.filter(student__in=self.student_set).values_list("discipline_id", flat=True)
                )
        except Exception:
            place_ids = []
            discipline_ids = []

        temp_props = {
            "academic_year": project.academic_year,
            "student": AuthStudentSerializer(student, context={"request": request}).data,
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


class StudentAreaProjectPlacesPdfView(StudentAreaFirewallMixin):
    """View to generate a PDF with the project places."""

    def get_object(self, queryset=None) -> Questioning:
        """Get the questioning object."""
        if not hasattr(self, "object"):
            self.object = get_object_or_404(
                Questioning.objects.prefetch_related("responses__content_object__place", "responses__updated_by"),
                period_id=self.kwargs.get("period_id"),
                type="project_place_information",
            )
            if self.object.project.education != self.get_education():
                raise PermissionDenied
        return self.object

    def get(self, request, *args, **kwargs):
        """Generate the PDF."""
        context = {"questioning": self.get_object()}
        pdf = PdfDocument(request, "pdfs/questioning.html", context)
        return pdf.response
