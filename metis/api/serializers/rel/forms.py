from rest_framework import serializers

from metis.models.rel.forms import FormResponse

from ..users import UserTinySerializer
from .base import NestedRelHyperlinkField, RelHyperlinkedField


class FormResponseSerializer(serializers.ModelSerializer):
    """Serializer for form responses."""

    self = NestedRelHyperlinkField(view_name="v1:form-response-detail")
    updated_by = UserTinySerializer(read_only=True)
    object_id = serializers.IntegerField(read_only=True)

    class Meta:  # noqa: D106
        model = FormResponse
        fields = ("id", "self", "data", "object_id", "questioning", "updated_at", "updated_by")


class FormResponsesMixin(serializers.ModelSerializer):
    """A mixin to add form responses to a model."""

    rel_form_responses = RelHyperlinkedField(view_name="v1:form-response-list")


class InfoSheetMixin(serializers.ModelSerializer):
    """A mixin to add info sheets to a model."""

    info_sheet = serializers.SerializerMethodField()

    def get_info_sheet(self, obj) -> dict:
        """Get the info sheet for the object."""
        try:
            # Use prefetched data instead of .first() to avoid N+1 queries
            info_sheets = list(obj.info_sheets.all())
            info_sheet = info_sheets[0] if info_sheets else None
            return info_sheet.data if info_sheet else {}
        except AttributeError:
            return {}
