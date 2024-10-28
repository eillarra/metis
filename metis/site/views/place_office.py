from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from metis.api.serializers import (
    EducationTinySerializer,
    FileSerializer,
    InternshipInertiaSerializer,
    PlaceSerializer,
    ProjectPlaceTinySerializer,
    ProjectSerializer,
    QuestioningTinySerializer,
)
from metis.models import Internship, Place, Project

from .inertia import InertiaView


class PlaceOfficeView(InertiaView):
    vue_entry_point = "apps/placeOffice/main.ts"

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        if not self.get_object().contacts.filter(user=request.user).exists():
            messages.error(
                request,
                "You don't have the necessary permissions to access this page.",
            )
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_object(self, queryset=None) -> Place:
        if not hasattr(self, "object"):
            queryset = Place.objects.select_related("education").prefetch_related(
                "updated_by", "contacts__user", "project_place_set"
            )
            self.object = get_object_or_404(queryset, id=self.kwargs.get("place_id"))
        return self.object

    def get_props(self, request, *args, **kwargs):
        place = self.get_object()
        projects = Project.objects.filter_by_place(place, prefetch_related=True)
        try:
            last_project = projects.get(name="AJ24-25")  # TODO: clean
        except Project.DoesNotExist:
            last_project = projects.first()
        is_admin = place.contacts.filter(user=request.user, is_admin=True).exists()
        # is_admin = place.user_is_admin(request.user)

        internships = Internship.objects.prefetch_related(
            "period__program_internship__block__internships", "discipline", "student__user", "mentors__user"
        ).filter(project_place__place=place, project=last_project, status=Internship.DEFINITIVE)

        if not is_admin:
            internships = internships.filter(mentors__user=request.user)

        # get questionings for places
        questioning_target_groups = ["project_places"]

        if internships.exists():
            questioning_target_groups.append("project_places_with_internship")

        questionings = last_project.questionings.filter(target_group__in=questioning_target_groups)

        return {
            "education": EducationTinySerializer(place.education).data,
            "files": FileSerializer(
                last_project.get_latest_files("place"), many=True, context={"request": request}
            ).data,
            "place": PlaceSerializer(place, context={"request": request}).data,
            "project": ProjectSerializer(last_project, context={"request": request}).data,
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
        return f"{self.get_object().name} - Stageplaats"

    @method_decorator(never_cache)
    def get(self, request, *args, **kwargs):
        """Serve the page."""
        return super().get(request, *args, **kwargs)
