from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from metis.models import Questioning
from metis.tasks.emails import schedule_questioning_email

from ...permissions import IsEducationOfficeMember
from ...serializers import FormResponseSerializer, ProjectPlaceTargetGroupSerializer, QuestioningSerializer
from .projects import ProjectNestedModelViewSet


class QuestioningViewSet(ProjectNestedModelViewSet):
    """API endpoint for managing questionings."""

    queryset = Questioning.objects.prefetch_related("project__education", "period", "updated_by")
    pagination_class = None
    permission_classes = (IsEducationOfficeMember,)
    serializer_class = QuestioningSerializer

    @action(detail=True, methods=["post"])
    def render_email(self, request, *args, **kwargs):
        """Render the questioning email with sample context."""
        questioning = self.get_object()

        from metis.services.templating import get_preview_context, is_preview_context_in_scope, render_context

        context = get_preview_context(
            questioning=questioning,
            user=request.user,
            student_id=request.data.get("student_id"),
            internship_id=request.data.get("internship_id"),
            project_place_id=request.data.get("project_place_id"),
            evaluation_id=request.data.get("evaluation_id"),
        )
        if not is_preview_context_in_scope(context, project=questioning.project):
            raise PermissionDenied("You do not have permission to render this email with this data.")

        subject_content = request.data.get("email_subject", questioning.email_subject)
        body_content = request.data.get("email_body", questioning.email_body)

        try:
            rendered_subject = render_context(subject_content, context)
            rendered_body = render_context(body_content, context)
        except Exception as e:
            rendered_subject = f"Error rendering subject: {e}"
            rendered_body = f"Error rendering body: {e}"

        return Response({"rendered_subject": rendered_subject, "rendered_body": rendered_body})

    @action(detail=True, methods=["get"])
    def responses(self, request, *args, **kwargs):
        """Get the responses for this questioning."""
        serializer = FormResponseSerializer(self.get_object().responses.all(), many=True, context={"request": request})
        return Response(serializer.data)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated])
    def options(self, request, *args, **kwargs):
        """Get the options for this questioning."""
        questioning = self.get_object()

        if questioning.type == Questioning.CUSTOM_FORM:
            return Response([])

        elif questioning.type == Questioning.STUDENT_TOPS:
            project_places_with_availability = (
                questioning.project.place_set.filter(
                    availability_set__period_id=questioning.period.id, availability_set__min__gt=0
                )
                .order_by("place__name")
                .prefetch_related(
                    "disciplines",
                    "place__type",
                    "place__location",
                    "place__addresses",
                    "place__info_sheets",
                )
                .distinct()
            )
            serializer = ProjectPlaceTargetGroupSerializer(
                project_places_with_availability, many=True, context={"request": request}
            )

        else:
            raise NotImplementedError

        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def send_emails(self, request, *args, **kwargs):
        """Send emails to the target group for this questioning."""
        ids = request.data.get("ids", [])

        if not ids:
            raise ValidationError({"ids": "No ids provided."})

        questioning = self.get_object()

        if not questioning.is_active:
            raise PermissionDenied("Questioning is not active.")

        schedule_questioning_email(questioning, filtered_ids=ids)

        return Response({"status": "ok", "message": "Emails scheduled."})
