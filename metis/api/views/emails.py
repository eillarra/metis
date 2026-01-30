from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.mixins import ListModelMixin, RetrieveModelMixin
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from metis.models import EmailLog, EmailTemplate
from metis.services.templating import get_preview_context, render_context

from ..permissions import IsEducationOfficeMember
from ..serializers.emails import (
    EducationEmailTemplateSerializer,
    EducationEmailTemplateTinySerializer,
    EmailSerializer,
    EmailTemplateSerializer,
    EmailTemplateTinySerializer,
    EmailTinySerializer,
)
from .educations import EducationNestedModelViewSet
from .stages.projects import ProjectNestedModelViewSet


class EmailTemplateViewSet(ListModelMixin, RetrieveModelMixin, GenericViewSet):
    """API endpoint for managing email templates."""

    queryset = EmailTemplate.objects.select_related("updated_by")
    pagination_class = None
    permission_classes = [IsAuthenticated]
    serializer_class = EmailTemplateSerializer

    def list(self, request, *args, **kwargs):
        """List all email templates."""
        self.queryset = self.queryset.defer("body")
        self.serializer_class = EmailTemplateTinySerializer
        return super().list(request, *args, **kwargs)


class EducationEmailTemplateViewSet(EducationNestedModelViewSet):
    """API endpoint for managing email templates by education."""

    queryset = EmailTemplate.objects.select_related("updated_by")
    pagination_class = None
    permission_classes = [IsEducationOfficeMember]
    serializer_class = EducationEmailTemplateSerializer

    def list(self, request, *args, **kwargs):
        """List all email templates."""
        self.queryset = self.queryset.defer("body")
        self.serializer_class = EducationEmailTemplateTinySerializer
        return super().list(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def render(self, request, *args, **kwargs):
        """Render the email template with context."""
        template = self.get_object()
        context = get_preview_context(
            education=template.education,
            user=request.user,
            student_id=request.data.get("student_id"),
            internship_id=request.data.get("internship_id"),
            project_place_id=request.data.get("project_place_id"),
            evaluation_id=request.data.get("evaluation_id"),
        )

        # Render
        subject_content = request.data.get("subject", template.subject)
        body_content = request.data.get("body", template.body)

        try:
            rendered_subject = render_context(subject_content, context)
            rendered_body = render_context(body_content, context)
        except Exception as e:
            rendered_subject = f"Error rendering subject: {e}"
            rendered_body = f"Error rendering body: {e}"

        return Response({"rendered_subject": rendered_subject, "rendered_body": rendered_body})


class ProjectEmailViewSet(ProjectNestedModelViewSet):
    """API endpoint for managing project places."""

    queryset = EmailLog.objects.prefetch_related("project__education").defer("body")
    pagination_class = None
    permission_classes = [IsEducationOfficeMember]
    serializer_class = EmailTinySerializer

    filter_backends = [SearchFilter]
    search_fields = ["subject"]

    def retrieve(self, request, *args, **kwargs):
        """Retrieve a single email."""
        self.queryset = self.queryset.defer(None)
        self.serializer_class = EmailSerializer
        return super().retrieve(request, *args, **kwargs)
