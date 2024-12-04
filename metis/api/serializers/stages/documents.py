from metis.models.stages.documents import DocumentType

from ..base import BaseModelSerializer


internship_lookup_fields = {
    "parent_lookup_education_id": "internship__project__education_id",
    "parent_lookup_project_id": "internship__project_id",
    "parent_lookup_internship_id": "internship_id",
}


class DocumentTypeSerializer(BaseModelSerializer):
    """Document type serializer."""

    class Meta:  # noqa: D106
        model = DocumentType
        exclude = []
