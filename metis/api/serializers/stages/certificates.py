from rest_framework import serializers

from metis.models.stages.certificates import CertificateData

from ..base import BaseModelSerializer, NestedHyperlinkField


internship_lookup_fields = {
    "parent_lookup_education_id": "internship__project__education_id",
    "parent_lookup_project_id": "internship__project_id",
    "parent_lookup_internship_id": "internship_id",
}


class CertificateDataSerializer(BaseModelSerializer):
    """Certificate data serializer."""

    self = NestedHyperlinkField("v1:project-internship-certificate-detail", nested_lookup=internship_lookup_fields)
    internship = serializers.PrimaryKeyRelatedField(read_only=True)
    duration = serializers.TimeField(read_only=True)
    url = serializers.SerializerMethodField()

    class Meta:  # noqa: D106
        model = CertificateData
        exclude = ["created_at", "created_by"]
        read_only_fields = ["is_approved"]

    def get_url(self, obj: CertificateData) -> str | None:
        """Get the URL for the generated PDF file of the certificate."""
        if not obj.is_approved:
            return None
        return obj.get_generated_file_url()
