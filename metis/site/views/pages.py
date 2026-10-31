from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator

from metis.api.serializers import EducationSerializer, EducationTinySerializer, PlaceSerializer, ProjectTinySerializer
from metis.models import Education, Place, Project

from .inertia import InertiaView


class HomeView(InertiaView):
    """Home page view for the application."""

    vue_entry_point = "apps/home/main.ts"


class DashboardView(InertiaView):
    """Dashboard view for the application.

    This view is accessible to all users and provides an overview of their
    educations, supervised projects, places, and student educations.
    """

    vue_entry_point = "apps/dashboard/main.ts"

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        """Dispatch the request to the appropriate method. Checks if the user is logged in."""
        return super().dispatch(request, *args, **kwargs)

    def get_props(self, request, *args, **kwargs):
        """Get the properties for the dashboard inertia view."""
        data = {
            "educations": [],
            "supervised_educations": [],
            "places": [],
            "student_educations": [],
        }

        if request.user.is_office_member:
            data["educations"] = list(
                EducationSerializer(request.user.education_set, many=True, context={"request": request}).data
            )

        if request.user.is_supervisor:
            projects = Project.objects.filter(supervisors__user_id=request.user.id)
            data["projects"] = list(ProjectTinySerializer(projects, many=True, context={"request": request}).data)

        if request.user.is_contact:
            places = Place.objects.get_queryset(prefetch_related=True).filter(contacts__user_id=request.user.id)
            data["places"] = list(PlaceSerializer(places, many=True, context={"request": request}).data)

        if request.user.is_student:
            educations = Education.objects.filter(projects__students__user_id=request.user.id).distinct()
            data["student_educations"] = list(
                EducationTinySerializer(educations, many=True, context={"request": request}).data
            )

        return data
