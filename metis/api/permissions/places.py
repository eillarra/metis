from typing import TYPE_CHECKING

from rest_framework.permissions import IsAuthenticated


if TYPE_CHECKING:
    from metis.models.places import Place


class IsPlaceAdmin(IsAuthenticated):
    """Place admins can only update the place information, nothing else."""

    allowed_actions = {"update", "partial_update"}

    def has_permission(self, request, view) -> bool:
        """Only authenticated users can update the place."""
        return super().has_permission(request, view) and view.action in self.allowed_actions

    def has_object_permission(self, request, view, obj: "Place") -> bool:
        """Only place admins can update the place."""
        if view.action in self.allowed_actions:
            return obj.user_is_admin(request.user)
        return False
