from rest_framework import serializers

from metis.models import ProjectSupervisor, User

from ..base import BaseModelSerializer, NestedHyperlinkField
from ..rel.remarks import RemarksMixin
from ..users import EmailAddressSerializer, UserLastLoginSerializer


project_lookup_fields = {
    "parent_lookup_education_id": "project__education_id",
    "parent_lookup_project_id": "project_id",
}


class ProjectSupervisorSerializer(RemarksMixin, BaseModelSerializer):
    """EducationSupervisor serializer."""

    self = NestedHyperlinkField("v1:project-supervisor-detail", nested_lookup=project_lookup_fields)
    project = serializers.PrimaryKeyRelatedField(read_only=True)
    user = UserLastLoginSerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(source="user", queryset=User.objects.all(), write_only=True)
    email_addresses = serializers.SerializerMethodField()

    class Meta:  # noqa: D106
        model = ProjectSupervisor
        exclude = ["created_at", "created_by"]

    def get_email_addresses(self, obj):
        """Return the email addresses of the user."""
        return EmailAddressSerializer(obj.user.emailaddress_set.all(), many=True).data
