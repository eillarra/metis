from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views import View

from metis.models import Project
from metis.services.file_generator.custom.revaki import RevakiEvaluationsExcel


class RevakiEvaluationsExcelView(View):
    """Generate a custom Excel file for a REVAKI project."""

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        """Check if the user can access the REVAKI data."""
        if self.kwargs.get("year") < 2024:
            raise PermissionDenied("This data is only available for 2024 and later.")

        if (
            self.get_project().education.can_be_managed_by(request.user)
            or self.get_project().supervisors.filter(user=request.user).exists()  # type: ignore
        ):
            return super().dispatch(request, *args, **kwargs)

        raise PermissionDenied

    def get_project(self, queryset=None) -> Project:
        """Get the project."""
        if not hasattr(self, "project"):
            year = str(self.kwargs.get("year"))
            self.project = get_object_or_404(Project, education__code="revaki", name=year)
        return self.project

    def get(self, request, *args, **kwargs):
        """Get a response with an Excel file."""
        return RevakiEvaluationsExcel(self.kwargs.get("year")).get_response()
