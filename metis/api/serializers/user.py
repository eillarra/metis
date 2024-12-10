from rest_framework import serializers

from metis.models.rel.signatures import Signature
from metis.models.stages import Student
from metis.models.users import User

from .rel.addresses import AddressesMixin
from .rel.forms import FormResponsesMixin, InfoSheetMixin
from .stages import NestedHyperlinkField, ProgramBlockSerializer, ProjectTinySerializer
from .stages.students import project_lookup_fields


class AuthUserSerializer(AddressesMixin, serializers.ModelSerializer):
    """User serializer for an authenticated user."""

    name = serializers.CharField(read_only=True)

    class Meta:  # noqa: D106
        model = User
        exclude = ("password", "first_name", "last_name")
        read_only_fields = ("is_staff", "is_superuser", "is_active", "date_joined", "last_login")


class AuthStudentSerializer(FormResponsesMixin, InfoSheetMixin, serializers.ModelSerializer):
    """Student serializer, used by the student itself, via Inertia."""

    self = NestedHyperlinkField("v1:project-student-detail", nested_lookup=project_lookup_fields)

    project = serializers.PrimaryKeyRelatedField(read_only=True)
    Project = ProjectTinySerializer(read_only=True, source="project")
    has_signed_required_texts = serializers.BooleanField(read_only=True)
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    User = AuthUserSerializer(read_only=True, source="user")
    Block = ProgramBlockSerializer(read_only=True, source="block")

    class Meta:  # noqa: D106
        model = Student
        exclude = ("created_at", "created_by")


class AuthSignatureSerializer(serializers.ModelSerializer):
    """Signature serializer, used by students / places."""

    url = serializers.CharField(read_only=True, source="get_absolute_url")

    class Meta:  # noqa: D106
        model = Signature
        exclude = ("uuid",)
