from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import SearchFilter

from metis.models import Discipline, ProjectPlace, ProjectPlaceAvailability

from ...permissions import ProjectNestedPermission
from ...serializers import ProjectPlaceAvailabilitySerializer, ProjectPlaceSerializer
from ..base import invalid_request
from .projects import ProjectNestedModelViewSet


class ProjectPlaceViewSet(ProjectNestedModelViewSet):
    """API endpoint for managing project places."""

    queryset = ProjectPlace.objects.select_related("place", "place__parent").prefetch_related(
        "availability_set",
        "disciplines",
        "place__contacts__user",
        "place__contacts__user__emailaddress_set",
        "place__contacts__updated_by",
        "place__education__updated_by",
        "place__updated_by",
        "place__addresses",
        "place__phone_numbers",
        "place__info_sheets",
        "updated_by",
    )
    pagination_class = None
    permission_classes = [ProjectNestedPermission]
    serializer_class = ProjectPlaceSerializer

    filter_backends = (SearchFilter,)
    search_fields = ("place__name", "place__code")

    def perform_create(self, serializer) -> None:
        """Create model instance."""
        self.validate(serializer)
        serializer.save(project=self.get_project(), created_by=self.request.user)

    def perform_update(self, serializer) -> None:
        self.validate(serializer)
        serializer.save(project=self.get_project(), updated_by=self.request.user)

    def validate(self, serializer) -> None:
        """Validate the place that is offered to the project.

        Runs the model's checks on the offered place so a project place cannot
        offer a place of another education or an umbrella place. The discipline
        check is done separately: the disciplines are a many-to-many relation
        that cannot be assigned on the transient instance ``clean`` would need.

        :raises ValidationError: If the offered place or its disciplines are
            invalid for this project's education.
        """
        place = serializer.validated_data.get("place") or getattr(serializer.instance, "place", None)
        disciplines = serializer.validated_data.get("disciplines")

        try:
            if place:
                ProjectPlace(project=self.get_project(), place=place).clean()
            if (
                disciplines
                and Discipline.objects.filter(id__in=[d.id for d in disciplines])
                .exclude(education=self.get_project().education)
                .exists()
            ):
                raise invalid_request("Disciplines are limited to the disciplines of the education.")
        except DjangoValidationError as exc:
            raise invalid_request(" ".join(exc.messages)) from exc

    @action(detail=True, methods=["put"])
    def availability(self, request, *args, **kwargs):
        """Update availability for a project place."""
        project_place = self.get_object()

        try:
            serializer = ProjectPlaceAvailabilitySerializer(data=request.data, many=True)
            serializer.is_valid(raise_exception=True)
            ModelClass = ProjectPlaceAvailabilitySerializer.Meta.model
            for data in serializer.validated_data:  # type: ignore
                ModelClass(project_place=project_place, **data).clean()
        except Exception as exc:
            raise ValidationError(str(exc)) from exc

        for availability in request.data:
            try:
                pc = ProjectPlaceAvailability.objects.get(project_place=project_place, period_id=availability["period"])
                pc.min = availability["min"]
                pc.max = availability["max"]
                pc.updated_by = request.user
                pc.save()
            except ProjectPlaceAvailability.DoesNotExist:
                ProjectPlaceAvailability.objects.create(
                    project_place=project_place,
                    period_id=availability["period"],
                    min=availability["min"],
                    max=availability["max"],
                    created_by=request.user,
                )

        return self.retrieve(request, *args, **kwargs)
