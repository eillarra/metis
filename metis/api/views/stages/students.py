from http import HTTPStatus as status

from django.contrib.contenttypes.models import ContentType
from rest_framework.decorators import action
from rest_framework.response import Response

from metis.models import InfoSheet, Student

from ...permissions import IsEducationOfficeMember, IsStudent, ProjectNestedPermission
from ...serializers import InternshipHistorySerializer, StudentSerializer
from .projects import ProjectNestedModelViewSet


class StudentViewSet(ProjectNestedModelViewSet):
    """API endpoint for managing students."""

    queryset = Student.objects.select_related("project", "user").prefetch_related(
        "block__internships", "updated_by", "user__socialaccount_set"
    )
    pagination_class = None
    permission_classes = [ProjectNestedPermission]
    serializer_class = StudentSerializer

    @action(detail=True, methods=["post"], permission_classes=[IsEducationOfficeMember | IsStudent])
    def info_sheet(self, request, *args, **kwargs):
        """Update the info sheet for the place."""
        InfoSheet.objects.update_or_create(
            content_type=ContentType.objects.get_for_model(Student),
            object_id=self.get_object().id,
            defaults={
                "data": request.data.get("data"),
                "updated_by": request.user,
            },
        )
        return Response(StudentSerializer(self.get_object(), context={"request": request}).data, status=status.OK)

    @action(detail=True, methods=["get"], permission_classes=[IsEducationOfficeMember | IsStudent])
    def internship_history(self, request, *args, **kwargs):
        """Retrieve the internship history."""
        return Response(
            InternshipHistorySerializer(
                self.get_object().get_internship_history(definitive_only=False), many=True, context={"request": request}
            ).data,
            status=status.OK,
        )
