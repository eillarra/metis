from http import HTTPStatus as status

from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from metis.models import ProjectSupervisor, User

from ...permissions import IsEducationOfficeMember
from ...serializers import ProjectSupervisorSerializer
from .projects import ProjectNestedModelViewSet


class ProjectSupervisorViewSet(ProjectNestedModelViewSet):
    """API endpoint for managing project supervisors."""

    queryset = ProjectSupervisor.objects.select_related("project", "user").prefetch_related("updated_by")
    pagination_class = None
    permission_classes = [IsEducationOfficeMember]
    serializer_class = ProjectSupervisorSerializer

    @action(detail=False, methods=["post"])
    def invite(self, request, *args, **kwargs):
        """Invite a new project supervisor."""
        emails = request.data.get("emails", [])

        if not emails:
            raise ValidationError({"emails": ["Must provide emails"]})

        user = User.create_from_name_emails(name=request.data.get("name"), emails=emails)
        superv = ProjectSupervisor.objects.create(project=self.get_project(), user=user, created_by=self.request.user)

        return Response(ProjectSupervisorSerializer(superv, context={"request": request}).data, status=status.CREATED)
