from typing import TYPE_CHECKING

from rest_framework.permissions import IsAuthenticated


if TYPE_CHECKING:
    from metis.models.stages.students import Student


class IsStudent(IsAuthenticated):
    """Place admins can only update the place information, nothing else."""

    allowed_actions = {"info_sheet"}

    def has_permission(self, request, view) -> bool:
        """Only authenticated users can update the student."""
        return super().has_permission(request, view) and view.action in self.allowed_actions

    def has_object_permission(self, request, view, obj: "Student") -> bool:
        """Only place admins can update the place."""
        if view.action in self.allowed_actions:
            return obj.user == request.user
        return False
