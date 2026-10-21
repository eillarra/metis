import json
import random
from http import HTTPStatus as status

from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import SearchFilter
from rest_framework.mixins import ListModelMixin, RetrieveModelMixin
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from metis.models import EmailLog, EmailPlan, EmailTemplate
from metis.services.email_context import resolve_template_schema, validate_template
from metis.services.templating import get_preview_context, is_preview_context_in_scope, render_context

from ..permissions import IsEducationOfficeMember
from ..serializers.emails import (
    EducationEmailTemplateSerializer,
    EducationEmailTemplateTinySerializer,
    EmailPlanSerializer,
    EmailPlanTinySerializer,
    EmailSerializer,
    EmailTemplateSerializer,
    EmailTemplateTinySerializer,
    EmailTinySerializer,
)
from .educations import EducationNestedModelViewSet
from .stages.projects import ProjectNestedModelViewSet


def _project_file_type_codes(project) -> list[str] | None:
    """Extract project-level file type codes from a project's configuration."""
    config = getattr(project, "configuration", None) or {}
    return [ft.get("code") for ft in (config.get("file_types") or []) if ft.get("code")]


def _places_file_type_codes(project) -> list[str] | None:
    """Extract place-level file type codes from a project's configuration."""
    config = getattr(project, "configuration", None) or {}
    places = config.get("places") or {}
    return [ft.get("code") for ft in (places.get("file_types") or []) if ft.get("code")]


def _document_type_codes(project) -> list[str] | None:
    """Extract document type codes attached to a project.

    Merges codes from two sources:
    - ``DocumentType`` rows (uploaded files, project-level)
    - ``generated_document_types`` from the education/project configuration
      (generated PDFs like ``affiche``, ``infofiche_student``, ``logboek``)
    """
    document_types = getattr(project, "document_types", None) or []
    codes = [dt.code for dt in document_types if getattr(dt, "code", None)]

    # Merge generated document type codes from the project configuration
    config = getattr(project, "configuration", None) or {}
    generated_types = config.get("generated_document_types", [])
    codes.extend(gdt["code"] for gdt in generated_types if gdt.get("code"))

    return codes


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
            project_id=request.data.get("project_id"),
        )
        if not is_preview_context_in_scope(context, education=self.get_education()):
            raise PermissionDenied("You do not have permission to render this template with this data.")

        # Render
        subject_content = request.data.get("subject", template.subject)
        body_content = request.data.get("body", template.body)

        try:
            rendered_subject = render_context(subject_content, context)
            rendered_body = render_context(body_content, context)
        except Exception as e:
            rendered_subject = f"Error rendering subject: {e}"
            rendered_body = f"Error rendering body: {e}"

        # Warn-only validation against the resolved context schema + project file types.
        warnings = []
        try:
            project = context.get("project")
            project_file_type_codes = _project_file_type_codes(project) if project else None
            places_file_type_codes = _places_file_type_codes(project) if project else None
            document_type_codes = _document_type_codes(project) if project else None
            schema = resolve_template_schema(template.code)
            warnings = validate_template(
                f"{subject_content}\n{body_content}",
                schema,
                project_file_type_codes=project_file_type_codes,
                places_file_type_codes=places_file_type_codes,
                document_type_codes=document_type_codes,
            )
        except Exception:  # noqa: BLE001 - validation must never break the render.
            warnings = []

        return Response(
            {
                "rendered_subject": rendered_subject,
                "rendered_body": rendered_body,
                "warnings": warnings,
            }
        )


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

    @action(detail=True, methods=["post"])
    def resend(self, request, *args, **kwargs):
        """Resend a previously sent email by creating a duplicate EmailLog.

        The new log is queued (sent_at=None) so the huey send_email task picks
        it up on its next cycle. A `_resend.id:{original_id}` tag is added for
        traceability while the original `_type:` tag is preserved.

        :returns: The serialized newly created EmailLog with HTTP 201.
        """
        email = self.get_object()

        if email.sent_at is None:
            return Response(
                {"detail": "Cannot resend an email that has not been sent yet."},
                status=status.BAD_REQUEST,
            )

        if email.has_queued_resend():
            return Response(
                {"detail": "A queued resend of this email already exists."},
                status=status.CONFLICT,
            )

        new_email = email.resend()
        serializer = EmailSerializer(new_email, context={"request": request})
        return Response(serializer.data, status=status.CREATED)


def _prefill_recipient_counts(plans: list[EmailPlan]) -> None:
    """Prefill ``_recipient_count`` on each plan, computed once per distinct filter set.

    The tiny serializer honours a precomputed ``_recipient_count`` attribute; without
    this, every plan in the list response runs the full recipient query chain (N+1).

    :param plans: The email plans to annotate.
    """
    from metis.models.emails import EmailPlanFilters
    from metis.services.email_recipients import EmailRecipientService

    counts: dict[tuple[int, str], int] = {}
    for plan in plans:
        key = (plan.project_id, json.dumps(plan.recipient_filters, sort_keys=True))
        if key not in counts:
            try:
                filters = EmailPlanFilters(**plan.recipient_filters)
                counts[key] = len(EmailRecipientService.get_recipients(plan.project, filters))
            except Exception:
                counts[key] = 0
        plan._recipient_count = counts[key]


class ProjectEmailPlanViewSet(ProjectNestedModelViewSet):
    """API endpoint for managing email plans."""

    queryset = EmailPlan.objects.select_related("created_by", "project__education")
    pagination_class = None
    permission_classes = [IsEducationOfficeMember]
    serializer_class = EmailPlanSerializer

    filter_backends = [SearchFilter]
    search_fields = ["subject", "content"]

    def get_queryset(self):
        """Filter email plans by project."""
        queryset = super().get_queryset()
        # Annotate with recipient count for performance
        return queryset.filter(project=self.get_project())

    def list(self, request, *args, **kwargs):
        """List email plans with tiny serializer, batching recipient count lookups."""
        self.serializer_class = EmailPlanTinySerializer

        plans = list(self.filter_queryset(self.get_queryset()))
        _prefill_recipient_counts(plans)

        serializer = self.get_serializer(plans, many=True)
        return Response(serializer.data)

    def perform_create(self, serializer):
        """Set project and created_by when creating."""
        project = self.get_project()
        serializer.save(project=project, created_by=self.request.user)

    @action(detail=True, methods=["post"])
    def preview_recipients(self, request, *args, **kwargs):
        """Preview recipients, optionally using new filters."""
        email_plan = self.get_object()

        filters_data = request.data.get("recipient_filters")
        if filters_data:
            from metis.models.emails import EmailPlanFilters
            from metis.services.email_recipients import EmailRecipientService

            try:
                filters = EmailPlanFilters(**filters_data)
                recipients = EmailRecipientService.get_recipients(email_plan.project, filters)
            except Exception as e:
                return Response({"error": f"Invalid recipient filters: {e}"}, status=400)
        else:
            recipients = email_plan.get_recipients()

        from ..serializers.users import UserLastLoginSerializer

        serializer = UserLastLoginSerializer(recipients, many=True)

        return Response(
            {
                "recipient_count": len(recipients),
                "recipients": serializer.data,
            }
        )

    @action(detail=False, methods=["post"])
    def preview_filters(self, request, *args, **kwargs):
        """Preview recipients for given filters without creating email plan."""
        project = self.get_project()

        # Validate filters using the same logic as EmailPlan
        from metis.models.emails import EmailPlanFilters

        try:
            filters = EmailPlanFilters(**request.data.get("recipient_filters", {}))
        except Exception as e:
            return Response({"error": f"Invalid recipient filters: {e}"}, status=400)

        # Get recipients using the service
        from metis.services.email_recipients import EmailRecipientService

        recipients = EmailRecipientService.get_recipients(project, filters)

        from ..serializers.users import UserLastLoginSerializer

        serializer = UserLastLoginSerializer(recipients, many=True)

        return Response(
            {
                "recipient_count": len(recipients),
                "recipients": serializer.data,
            }
        )

    def _send_test_email(self, request, project, subject, content, context):
        from metis.services.mailer import render_context, schedule_email

        try:
            rendered_subject = render_context(subject, context)
            rendered_body = render_context(content, context)

            tags = ["_type:email_plan.test", f"user.id:{request.user.id}"]
            if context.get("internship"):
                tags.append(f"internship.id:{context['internship'].id}")

            schedule_email(
                from_email=project.from_email,
                to=[request.user.email],  # Send to current user
                reply_to=project.get_reply_to(suppress_if_from=True),
                subject=f"[TEST] {rendered_subject}",
                text_content=rendered_body,
                log_user=request.user,
                log_project=project,
                tags=tags,
            )

        except Exception as e:
            return Response({"error": f"Error sending test email: {e}"}, status=400)

        return Response({"status": "sent", "to": request.user.email})

    @action(detail=False, methods=["post"], url_path="render_preview")
    def render_preview_draft(self, request, *args, **kwargs):
        """Render the email plan with context."""
        project = self.get_project()

        subject = request.data.get("subject", "")
        content = request.data.get("content", "")

        # Try to find a recipient for context
        from metis.models.emails import EmailPlanFilters
        from metis.services.email_recipients import EmailRecipientService

        filters_data = request.data.get("recipient_filters", {})
        recipient_id = request.data.get("recipient_id")

        try:
            filters = EmailPlanFilters(**filters_data)
            contexts = EmailRecipientService.get_recipients_with_context(project, filters)

            if recipient_id:
                base_context = next((c for c in contexts if c["user"].id == int(recipient_id)), None)
            else:
                base_context = random.choice(contexts) if contexts else None
        except Exception:
            base_context = None

        context = {
            "site_url": "https://metis.ugent.be",
            "project": project,
            "student": None,
            "user": None,
            "internship": None,
            "place": None,
        }

        if base_context:
            context.update(base_context)
        else:
            dummy = type("User", (), {"first_name": "Test", "last_name": "User", "email": "test@example.com"})()
            context["user"] = dummy
            context["student"] = dummy

        try:
            rendered_subject = render_context(subject, context)
            rendered_body = render_context(content, context)
        except Exception as e:
            rendered_subject = f"Error rendering subject: {e}"
            rendered_body = f"Error rendering body: {e}"

        return Response({"rendered_subject": rendered_subject, "rendered_body": rendered_body})

    @action(detail=True, methods=["post"], url_path="render_preview")
    def render_preview(self, request, *args, **kwargs):
        """Preview an existing email plan."""
        plan = self.get_object()
        project = plan.project

        # Use request data if provided (previewing changes), else plan data
        subject = request.data.get("subject", plan.subject)
        content = request.data.get("content", plan.content)

        # Merge filters: start with plan filters, update with request filters
        from metis.models.emails import EmailPlanFilters

        filters_data = request.data.get("recipient_filters", {})

        if filters_data:
            try:
                filters = EmailPlanFilters(**filters_data)
            except Exception:
                filters = plan.get_recipient_filters()
        else:
            filters = plan.get_recipient_filters()

        # Determine recipient
        from metis.services.email_recipients import EmailRecipientService

        recipient_id = request.data.get("recipient_id")
        contexts = EmailRecipientService.get_recipients_with_context(project, filters)

        if recipient_id:
            base_context = next((c for c in contexts if c["user"].id == int(recipient_id)), None)
        else:
            base_context = random.choice(contexts) if contexts else None

        context = {
            "site_url": "https://metis.ugent.be",
            "project": project,
            "student": None,
            "user": None,
            "internship": None,
            "place": None,
        }

        if base_context:
            context.update(base_context)
        else:
            dummy = type("User", (), {"first_name": "Test", "last_name": "User", "email": "test@example.com"})()
            context["user"] = dummy
            context["student"] = dummy

        try:
            rendered_subject = render_context(subject, context)
            rendered_body = render_context(content, context)
        except Exception as e:
            rendered_subject = f"Error rendering subject: {e}"
            rendered_body = f"Error rendering body: {e}"

        return Response({"rendered_subject": rendered_subject, "rendered_body": rendered_body})

    @action(detail=False, methods=["post"], url_path="send_test")
    def send_test_draft(self, request, *args, **kwargs):
        """Send a test email to the current user."""
        project = self.get_project()
        subject = request.data.get("subject", "")
        content = request.data.get("content", "")

        # Try to find a recipient for context
        from metis.models.emails import EmailPlanFilters
        from metis.services.email_recipients import EmailRecipientService

        filters_data = request.data.get("recipient_filters", {})
        try:
            filters = EmailPlanFilters(**filters_data)
            contexts = EmailRecipientService.get_recipients_with_context(project, filters)
            base_context = random.choice(contexts) if contexts else None
        except Exception:
            base_context = None

        context = {
            "site_url": "https://metis.ugent.be",
            "project": project,
            "student": None,
            "user": None,
            "internship": None,
            "place": None,
        }

        if base_context:
            context.update(base_context)
        else:
            dummy = type("User", (), {"first_name": "Test", "last_name": "User", "email": "test@example.com"})()
            context["user"] = dummy
            context["student"] = dummy

        return self._send_test_email(request, project, subject, content, context)

    @action(detail=True, methods=["post"], url_path="send_test")
    def send_test(self, request, *args, **kwargs):
        """Send a test email for an existing plan."""
        plan = self.get_object()
        project = plan.project

        # Use request data if provided (previewing changes), else plan data
        subject = request.data.get("subject", plan.subject)
        content = request.data.get("content", plan.content)

        # Merge filters: start with plan filters, update with request filters
        from metis.models.emails import EmailPlanFilters

        filters_data = request.data.get("recipient_filters", {})

        if filters_data:
            try:
                filters = EmailPlanFilters(**filters_data)
            except Exception:
                filters = plan.get_recipient_filters()
        else:
            filters = plan.get_recipient_filters()

        from metis.services.email_recipients import EmailRecipientService

        contexts = EmailRecipientService.get_recipients_with_context(project, filters)
        base_context = random.choice(contexts) if contexts else None

        context = {
            "site_url": "https://metis.ugent.be",
            "project": project,
            "student": None,
            "user": None,
            "internship": None,
            "place": None,
        }

        if base_context:
            context.update(base_context)
        else:
            dummy = type("User", (), {"first_name": "Test", "last_name": "User", "email": "test@example.com"})()
            context["user"] = dummy
            context["student"] = dummy

        return self._send_test_email(request, project, subject, content, context)
