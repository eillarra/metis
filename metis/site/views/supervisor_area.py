from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views import View

from metis.api.serializers import EducationSerializer, ProgramSerializer, ProjectSerializer
from metis.models import Project

from .inertia import InertiaView


class SupervisorAreaFirewallMixin(View):
    """Mixin to check if the user has the necessary permissions to access this page."""

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        """Check if the user is a supervisor of the project."""
        if not self.get_project().supervisors.filter(user_id=request.user.id).exists():  # type: ignore
            messages.error(
                request,
                "You don't have the necessary permissions to access this page.",
            )
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_project(self) -> Project:
        """Get the project for the current view."""
        if not hasattr(self, "project"):
            self.project = get_object_or_404(Project, id=self.kwargs.get("project_id"))
        return self.project


class SupervisorAreaView(SupervisorAreaFirewallMixin, InertiaView):
    """Page for the supervisor area."""

    vue_entry_point = "apps/supervisorArea/main.ts"

    def get_props(self, request, *args, **kwargs):
        """Get the props for the supervisor area view."""
        supervised_projects = Project.objects.filter(supervisors__user_id=request.user.id)
        programs = self.get_project().education.programs.prefetch_related("blocks")

        return {
            "education": EducationSerializer(self.get_project().education, context={"request": request}).data,
            "programs": ProgramSerializer(programs, many=True, context={"request": request}).data,
            "projects": ProjectSerializer(supervised_projects, many=True, context={"request": request}).data,
        }

    def get_page_title(self, request, *args, **kwargs) -> str:
        """Get the page title for the supervisor area."""
        return f"{self.get_project().full_name} - Stagebegeleiding"
