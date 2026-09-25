from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from metis.services.templating import get_preview_context, is_preview_context_in_scope, render_context

from ...permissions import IsSharedRelManager
from ...serializers.rel.texts import TextEntrySerializer
from .base import RelModelViewSet


class TextEntryViewSet(RelModelViewSet):
    auto_created_by = True
    pagination_class = None
    permission_classes = (IsSharedRelManager,)
    serializer_class = TextEntrySerializer

    def get_queryset(self):
        return self.get_content_object().texts.select_related("updated_by")  # type: ignore

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def render(self, request, *args, **kwargs):
        """Render the text entry with context."""
        text_entry = self.get_object()
        content_object = text_entry.content_object
        model_name = text_entry.content_type.model

        # Determine context data
        context = {}

        preview_kwargs = {
            "user": request.user,
            "student_id": request.data.get("student_id"),
            "internship_id": request.data.get("internship_id"),
            "project_place_id": request.data.get("project_place_id"),
            "evaluation_id": request.data.get("evaluation_id"),
        }

        # 1. Base context from content object
        if model_name == "project":
            context = get_preview_context(project=content_object, **preview_kwargs)
        elif model_name == "education":
            context = get_preview_context(education=content_object, **preview_kwargs)
        else:
            context[model_name] = content_object
            # Try to populate context with other parameters if provided
            # This handles cases where text is engaged on other objects but we still want student context
            if any(preview_kwargs.values()):
                # We can try to use get_preview_context just for the params?
                # But get_preview_context expects project or education usually.
                # If we have student_id, we can find project.
                extra_context = get_preview_context(**preview_kwargs)
                context.update(extra_context)

        # 2. Scope check: only office members of a project/education text may preview any of its
        # students (and unsaved text); everyone else only gets the stored text with their own data.
        is_manager = model_name in ("project", "education") and content_object.can_be_managed_by(request.user)
        if model_name == "project" and is_manager:
            in_scope = is_preview_context_in_scope(context, project=content_object)
        elif is_manager:
            in_scope = is_preview_context_in_scope(context, education=content_object)
        else:
            in_scope = is_preview_context_in_scope(context, student_user=request.user)

        if not in_scope:
            raise PermissionDenied("You do not have permission to render this text.")

        # Render
        text_content = request.data.get("text_content", text_entry.text) if is_manager else text_entry.text
        rendered_text = render_context(text_content, context)
        return Response({"rendered_text": rendered_text})
