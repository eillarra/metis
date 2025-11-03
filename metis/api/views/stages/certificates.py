from http import HTTPStatus as status

from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.response import Response

from metis.models import CertificateData, Signature

from ...serializers import CertificateDataSerializer
from .internships import InternshipNestedModelViewSet


class CertificatePermissions(BasePermission):
    """Permissions for certificate data."""

    def has_permission(self, request, view):
        """Check if the user has permission to access the view."""
        if not bool(request.user and request.user.is_authenticated):
            return False

        internship = view.get_internship()

        if request.method in SAFE_METHODS:
            return (
                internship.education.can_be_managed_by(request.user)
                or internship.project.supervisors.filter(user=request.user).exists()
                or internship.student.user == request.user
            )

        if request.method == "POST" and request.resolver_match.url_name == "project-internship-certificate-approve":
            return internship.education.can_be_managed_by(request.user)

        return internship.student.user == request.user

    def has_object_permission(self, request, view, obj):
        """Check if the user has permission to manipulate the Certificate object."""
        if request.method in SAFE_METHODS:
            return True

        if request.method == "POST" and request.resolver_match.url_name == "project-internship-certificate-approve":
            return obj.internship.education.can_be_managed_by(request.user)

        return obj.internship.student.user == request.user


class CertificateViewSet(InternshipNestedModelViewSet):
    """API endpoint for certificate data."""

    queryset = CertificateData.objects.prefetch_related("internship__project__education")
    pagination_class = None
    permission_classes = [CertificatePermissions]
    serializer_class = CertificateDataSerializer

    def perform_update(self, serializer) -> None:
        """Update model instance, reseting the approval status.

        Students can only update approved certificates if they pass the "__reapprove" flag
        """
        reapprove = self.request.data.get("__reapprove", False)  # type: ignore

        if serializer.instance.is_approved and not reapprove:  # type: ignore
            raise PermissionDenied("Cannot update approved certificate without reapproval request")

        # Remove __reapprove from request data
        self.request.data.pop("__reapprove", None)  # type: ignore

        # For validation, treat as if not approved when reapproving
        if reapprove:
            serializer.validated_data["is_approved"] = False

        self.validate(serializer)
        serializer.save(internship=self.get_internship(), is_approved=False, updated_by=self.request.user)

    @action(detail=True, methods=["post"])
    def approve(self, request, *args, **kwargs):
        """Approve certificate data."""
        from metis.services.mailer.certificates import schedule_certificate_approved_notification

        certificate_data = self.get_object()
        signed_text = request.data.get("signed_text", "")
        signature = Signature.objects.create(
            content_object=certificate_data, user=request.user, signed_text=signed_text
        )
        CertificateData.approve(certificate_data, signature)

        schedule_certificate_approved_notification(certificate_data)

        return Response(status=status.NO_CONTENT)
