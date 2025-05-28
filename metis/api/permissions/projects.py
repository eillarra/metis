from typing import TYPE_CHECKING

from rest_framework.permissions import SAFE_METHODS, BasePermission


if TYPE_CHECKING:
    from ..views.stages.projects import ProjectNestedModelViewSet


class ProjectNestedPermission(BasePermission):
    """Permissions for project nested viewsets at management level.

    Basically, education office members can do everything, supervisors can only read.
    """

    def has_permission(self, request, view: "ProjectNestedModelViewSet"):
        """Check if the user has permission to access the view."""
        if not bool(request.user and request.user.is_authenticated):
            return False

        project = view.get_project()

        if request.method in SAFE_METHODS:
            return (
                project.education.can_be_managed_by(request.user)
                or project.supervisors.filter(user=request.user).exists()  # type: ignore
            )

        return project.education.can_be_managed_by(request.user)

    def has_object_permission(self, request, view: "ProjectNestedModelViewSet", obj):
        """Check if the user has permission to manipulate the Timesheet object."""
        if request.method in SAFE_METHODS:
            return True

        return view.get_project().education.can_be_managed_by(request.user)
