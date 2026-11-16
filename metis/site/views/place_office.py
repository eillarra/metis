from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import models
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic.base import RedirectView

from metis.api.serializers import (
    EducationTinySerializer,
    FileSerializer,
    InternshipInertiaSerializer,
    PlaceSerializer,
    ProjectPlaceTinySerializer,
    ProjectSerializer,
    QuestioningTinySerializer,
)
from metis.models import Internship, Place, Project, ProjectPlace

from .inertia import InertiaView


class PlaceOfficeFirewallMixin:
    """Mixin to check if the user has the necessary permissions to access place office."""

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):  # noqa: D102
        if not self.get_place().contacts.filter(user=request.user).exists():
            messages.error(
                request,
                "You don't have the necessary permissions to access this page.",
            )
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_place_queryset(self) -> models.QuerySet[Place]:
        """Get the queryset used to fetch the place of the page."""
        return Place.objects.get_queryset(prefetch_related=True).prefetch_related(
            Prefetch(
                "project_place_set",
                queryset=ProjectPlace.objects.select_related("place").prefetch_related(
                    "availability_set", "disciplines"
                ),
            )
        )

    def get_place(self, queryset=None) -> Place:
        """Get the place object."""
        if not hasattr(self, "place"):
            self.place = get_object_or_404(self.get_place_queryset(), id=self.kwargs.get("place_id"))
        return self.place


class PlaceOfficeRedirectView(PlaceOfficeFirewallMixin, RedirectView):
    """Redirect to the latest place office project."""

    def get_place_queryset(self) -> models.QuerySet[Place]:
        """Only the place and its education are read here."""
        return Place.objects.select_related("education")

    def get_redirect_url(self, *args, **kwargs):
        """Get the redirect URL to the latest project."""
        place = self.get_place()
        projects = Project.objects.filter_by_place(place)
        last_project = projects.first()
        return reverse("place_office", args=[self.kwargs.get("place_id"), last_project.id])


class PlaceOfficeView(PlaceOfficeFirewallMixin, InertiaView):
    """Page for the place office."""

    vue_entry_point = "apps/placeOffice/main.ts"

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):  # noqa: D102
        # Validate user has access to the requested project
        place = self.get_place()
        projects = Project.objects.filter_by_place(place)
        if not projects.filter(id=self.kwargs.get("project_id")).exists():
            messages.error(
                request,
                "You don't have the necessary permissions to access this page.",
            )
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_props(self, request, *args, **kwargs):
        """Get the props for the Vue app."""
        place = self.get_place()
        project_id = self.kwargs.get("project_id")
        project = Project.objects.get(id=project_id)
        projects = Project.objects.filter_by_place(place, prefetch_related=True)
        is_admin = place.contacts.filter(user=request.user, is_admin=True).exists()

        internships = Internship.objects.prefetch_related(
            "period__program_internship__block__internships", "discipline", "student__user", "mentors__user"
        ).filter(project_place__place=place, project=project, status=Internship.DEFINITIVE)

        if not is_admin:
            internships = internships.filter(mentors__user=request.user)

        # get questionings for places
        questioning_target_groups = ["project_places"]

        if internships.exists():
            questioning_target_groups.append("project_places_with_internship")

        questionings = project.questionings.filter(target_group__in=questioning_target_groups).select_related(
            "period", "project__education", "updated_by"
        )

        return {
            "education": EducationTinySerializer(place.education).data,
            "files": FileSerializer(project.get_latest_files("place"), many=True, context={"request": request}).data,
            "place": PlaceSerializer(place, context={"request": request}).data,
            "project": ProjectSerializer(project, context={"request": request}).data,
            "projects": ProjectSerializer(projects, many=True, context={"request": request}).data,
            "project_places": ProjectPlaceTinySerializer(
                place.project_place_set, many=True, context={"request": request}
            ).data,
            "internships": InternshipInertiaSerializer(internships, many=True, context={"request": request}).data,
            "questionings": QuestioningTinySerializer(questionings, many=True, context={"request": request}).data,
            "contact_places": [
                {
                    "id": place.id,
                    "name": f"{place.education.short_name}: {place.name}",
                }
                for place in Place.objects.filter(contacts__user_id=request.user.id).select_related("education")
            ],
        }

    def get_page_title(self, request, *args, **kwargs) -> str:
        """Get the page title."""
        return f"{self.get_place().name} - Stageplaats"

    @method_decorator(never_cache)
    def get(self, request, *args, **kwargs):
        """Serve the page."""
        return super().get(request, *args, **kwargs)
