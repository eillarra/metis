from rest_framework import serializers

from metis.models.emails import EmailLog, EmailPlan, EmailTemplate

from .base import NestedHyperlinkField
from .rel import RemarksMixin
from .stages.internships import InternshipWithStudentSerializer
from .users import UserTinySerializer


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
    context_schema = serializers.SerializerMethodField()

    class Meta:  # noqa: D106
        model = EmailTemplate
        fields = "__all__"
        read_only_fields = ["id", "code", "description", "language"]

    def get_context_schema(self, obj):
        """Resolve the EmailContextSchema for this template's code."""
        from metis.services.email_context import resolve_template_schema

        return resolve_template_schema(obj.code).model_dump()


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


class EmailPlanTinySerializer(serializers.ModelSerializer):
    """Email plan tiny serializer for list view."""

    self = NestedHyperlinkField("v1:project-email-plan-detail", nested_lookup=project_lookup_fields)
    created_by = UserTinySerializer(read_only=True)
    recipient_count = serializers.SerializerMethodField()

    class Meta:  # noqa: D106
        model = EmailPlan
        fields = [
            "id",
            "self",
            "subject",
            "content",
            "recipient_filters",
            "send_at",
            "is_draft",
            "is_direct",
            "created_by",
            "created_at",
            "processed_at",
            "recipient_count",
        ]

    def get_recipient_count(self, obj):
        """Get count of recipients without serializing all users."""
        if hasattr(obj, "_recipient_count"):
            return obj._recipient_count
        try:
            return len(obj.get_recipients())
        except Exception:
            # If there's an error getting recipients (e.g., invalid filters), return 0
            return 0


class EmailPlanSerializer(serializers.ModelSerializer):
    """Email plan serializer for detail view and creation."""

    self = NestedHyperlinkField("v1:project-email-plan-detail", nested_lookup=project_lookup_fields)
    created_by = UserTinySerializer(read_only=True)
    recipients = UserTinySerializer(many=True, read_only=True)
    recipient_count = serializers.SerializerMethodField()

    class Meta:  # noqa: D106
        model = EmailPlan
        fields = [
            "id",
            "self",
            "subject",
            "content",
            "recipient_filters",
            "send_at",
            "is_draft",
            "is_direct",
            "created_by",
            "created_at",
            "processed_at",
            "recipients",
            "recipient_count",
        ]
        read_only_fields = ["id", "created_by", "created_at", "processed_at"]

    def validate_recipient_filters(self, value):
        """Validate recipient filters using Pydantic."""
        from metis.models.emails import EmailPlanFilters

        # Allow None value (for partial updates or if not set)
        if value is None:
            return value

        try:
            EmailPlanFilters(**value)
        except Exception as e:
            raise serializers.ValidationError(f"Invalid recipient filters: {e}") from e
        return value

    def validate_send_at(self, value):
        """Validate send_at is not None."""
        if value is None:
            raise serializers.ValidationError("Send time is required")
        return value

    def get_recipient_count(self, obj):
        """Get count of recipients without serializing all users."""
        if hasattr(obj, "_recipient_count"):
            return obj._recipient_count
        try:
            return len(obj.get_recipients())
        except Exception:
            # If there's an error getting recipients (e.g., invalid filters), return 0
            return 0

    def to_representation(self, instance):
        """Optimize recipient loading for detail views."""
        ret = super().to_representation(instance)
        # Only include full recipient details if explicitly requested
        request = self.context.get("request")
        if request and request.query_params.get("include_recipients") == "true":
            ret["recipients"] = UserTinySerializer(instance.get_recipients(), many=True).data
        else:
            # Remove recipients field for performance in list views
            ret.pop("recipients", None)
        return ret
