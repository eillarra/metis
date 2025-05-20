from rest_framework import serializers

from metis.models.emails import EmailLog, EmailTemplate

from .base import NestedHyperlinkField
from .rel import RemarksMixin
from .stages.internships import InternshipWithStudentSerializer


education_lookup_fields = {
    "parent_lookup_education_id": "education_id",
}

project_lookup_fields = {
    "parent_lookup_education_id": "project__education_id",
    "parent_lookup_project_id": "project_id",
}


class EmailTemplateTinySerializer(RemarksMixin, serializers.ModelSerializer):
    """Email template tiny serializer."""

    self = serializers.HyperlinkedIdentityField(view_name="v1:email-template-detail", read_only=True)

    class Meta:  # noqa: D106
        model = EmailTemplate
        fields = ["id", "self", "rel_remarks", "code", "description", "subject", "language", "tags"]


class EducationEmailTemplateTinySerializer(EmailTemplateTinySerializer):
    """Email template tiny serializer for education."""

    self = NestedHyperlinkField("v1:education-email-template-detail", nested_lookup=education_lookup_fields)


class EmailTemplateSerializer(RemarksMixin, serializers.ModelSerializer):
    """Email template serializer."""

    self = serializers.HyperlinkedIdentityField(view_name="v1:email-template-detail", read_only=True)
    education = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:  # noqa: D106
        model = EmailTemplate
        fields = "__all__"
        read_only_fields = ["id", "code", "description", "language"]


class EducationEmailTemplateSerializer(EmailTemplateSerializer):
    """Email template serializer for education."""

    self = NestedHyperlinkField("v1:education-email-template-detail", nested_lookup=education_lookup_fields)


class EmailTinySerializer(serializers.ModelSerializer):
    """Email tiny serializer."""

    self = NestedHyperlinkField("v1:project-email-detail", nested_lookup=project_lookup_fields)

    class Meta:  # noqa: D106
        model = EmailLog
        fields = ["id", "self", "sent_at", "subject", "to", "bcc", "reply_to", "tags"]


class EmailSerializer(serializers.ModelSerializer):
    """Email serializer."""

    internship = InternshipWithStudentSerializer(read_only=True)

    class Meta:  # noqa: D106
        model = EmailLog
        fields = "__all__"
