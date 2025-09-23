from rest_framework import serializers

from metis.models.rel.files import File

from ..base import TagsMixin
from .base import NestedRelHyperlinkField, RelHyperlinkedField


class FileSerializer(TagsMixin, serializers.ModelSerializer):
    """File serializer."""

    self = NestedRelHyperlinkField(view_name="v1:file-detail")
    url = serializers.URLField(read_only=True)
    shared_url = serializers.SerializerMethodField()

    class Meta:  # noqa: D106
        model = File
        write_only_fields = ["file"]
        exclude = ["content_type", "object_id"]

    def get_shared_url(self, obj):
        """Get shared URL for file if public access is allowed, otherwise return None."""
        try:
            # Check if public access is allowed for this file
            if obj._is_public_access_allowed():
                # Get the request from context to build absolute URLs
                request = self.context.get("request")
                return obj.get_shared_url(request)
            return None
        except Exception:
            # If anything goes wrong, return None (file cannot be shared)
            return None


class FilesMixin(serializers.ModelSerializer):
    """Addresses mixin."""

    rel_files = RelHyperlinkedField(view_name="v1:file-list")
