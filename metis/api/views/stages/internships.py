from http import HTTPStatus as status

from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from metis.models import Education, Internship, Mentor, Project, Signature, Supervisor, User
from metis.services.mailer.internships import (
    get_place_recipient_emails,
    schedule_internship_approve_email,
    schedule_internship_approved_email,
    schedule_internship_definitive_email,
    schedule_internship_definitive_student_email,
)

from ...permissions import IsEducationOfficeMember, ProjectNestedPermission
from ...serializers import (
    InternshipInertiaSerializer,
    InternshipSerializer,
    MentorTinySerializer,
    SupervisorTinySerializer,
)
from ..base import BaseModelViewSet
from .projects import ProjectNestedModelViewSet


class CanManageInternshipPlace(IsAuthenticated):
    """Permission class for managing a place."""

    def has_object_permission(self, request, view, obj):
        """Check if the user has permission to manipulate the Internship object."""
        return obj.place.can_be_managed_by(request.user)


class InternshipViewSet(ProjectNestedModelViewSet):
    """API endpoint for managing internships."""

    queryset = Internship.objects.prefetch_related(
        "project__education", "mentors__user", "supervisors__user", "updated_by"
    )
    pagination_class = None
    permission_classes = [ProjectNestedPermission]
    serializer_class = InternshipSerializer

    def get_queryset(self):
        """Get queryset for internships.

        Returns internships that the user can access:
        - Education office members: all internships for the project
        - Project supervisors: only internships where they are assigned as a supervisor
        - Place admins/contacts: only internships for places they can manage
        """
        from django.db.models import Q

        queryset = super().get_queryset()

        # Education office members see all internships
        if self.get_project().education.can_be_managed_by(self.request.user):
            return queryset

        # Build filter conditions
        filters = Q()

        # Project supervisors see internships they supervise
        if self.get_project().supervisors.filter(user=self.request.user).exists():
            filters |= Q(supervisors__user=self.request.user)

        # Place contacts/admins see internships for their places
        place_ids = self.request.user.contact_set.values_list("place_id", flat=True)
        if place_ids.exists():
            filters |= Q(project_place__place_id__in=place_ids)

        return queryset.filter(filters).distinct() if filters else queryset.none()

    def get_serializer_class(self):
        """Return appropriate serializer class based on action."""
        if self.action == "retrieve":
            return InternshipInertiaSerializer
        return self.serializer_class

    def _check_user_id(self, request) -> int:
        user_id = request.data.get("user_id", None)

        if not user_id or not User.objects.filter(id=user_id).exists():
            raise ValidationError({"user_id": "No valid user id provided."})

        return user_id

    @action(detail=True, methods=["post"], permission_classes=[CanManageInternshipPlace])
    def add_mentor(self, request, *args, **kwargs):
        """Add mentor to internship."""
        user_id = self._check_user_id(request)
        mentor = Mentor.objects.create(internship=self.get_object(), user_id=user_id, created_by=request.user)
        serializer = MentorTinySerializer(mentor)
        return Response(serializer.data, status=status.CREATED, headers=self.get_success_headers(serializer.data))

    @action(detail=True, methods=["post"], permission_classes=[CanManageInternshipPlace])
    def remove_mentor(self, request, *args, **kwargs):
        """Remove mentor from internship."""
        user_id = self._check_user_id(request)
        mentor = Mentor.objects.get(internship=self.get_object(), user_id=user_id)
        mentor.delete()
        return Response(status=status.NO_CONTENT)

    @action(detail=True, methods=["post"], permission_classes=[IsEducationOfficeMember])
    def add_supervisor(self, request, *args, **kwargs):
        """Add supervisor to internship."""
        user_id = self._check_user_id(request)
        supervisor = Supervisor.objects.create(internship=self.get_object(), user_id=user_id, created_by=request.user)
        serializer = SupervisorTinySerializer(supervisor)
        return Response(serializer.data, status=status.CREATED, headers=self.get_success_headers(serializer.data))

    @action(detail=True, methods=["post"], permission_classes=[IsEducationOfficeMember])
    def remove_supervisor(self, request, *args, **kwargs):
        """Remove supervisor from internship."""
        user_id = self._check_user_id(request)
        supervisor = Supervisor.objects.get(internship=self.get_object(), user_id=user_id)
        supervisor.delete()
        return Response(status=status.NO_CONTENT)

    @action(detail=True, methods=["post"], permission_classes=[CanManageInternshipPlace])
    def approve(self, request, *args, **kwargs):
        """Approve internship."""
        internship = self.get_object()
        signed_text = request.data.get("signed_text", "")

        signature = Signature.objects.create(content_object=internship, user=request.user, signed_text=signed_text)
        Internship.approve(internship, signature)

        schedule_internship_approved_email(internship, to="student")
        # schedule_internship_approved_email(internship, to="place")

        return Response(status=status.NO_CONTENT)

    @action(detail=True, methods=["post"], permission_classes=[IsEducationOfficeMember])
    def send_email(self, request, *args, **kwargs):
        """Send template email to internship."""
        internship = self.get_object()
        email_code = request.data.get("code", "_____invalid_code_____")

        try:
            schedule_email = {
                "internship.approve": schedule_internship_approve_email,
                "internship.approved": schedule_internship_approved_email,
                "internship.definitive": schedule_internship_definitive_email,
                "internship.definitive.student": schedule_internship_definitive_student_email,
            }[email_code]
        except KeyError as exc:
            raise ValidationError({"code": "Invalid email code."}) from exc

        # Place-directed emails require an admin contact on the place.
        if email_code in ("internship.approve", "internship.definitive") and not get_place_recipient_emails(internship):
            return Response(
                {"detail": "No place admin contact found for this internship's place."},
                status=status.BAD_REQUEST,
            )

        try:
            schedule_email(internship)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.BAD_REQUEST)

        return Response(status=status.NO_CONTENT)


class InternshipNestedModelViewSet(BaseModelViewSet):
    """Base viewset for internship child models."""

    _internship = None

    def get_queryset(self):
        """Get queryset for internship child models."""
        return super().get_queryset().filter(internship=self.get_internship())

    def get_education(self) -> "Education":
        """Get education from internship object."""
        return self.get_project().education

    def get_project(self) -> "Project":
        """Get project from internship object."""
        return self.get_internship().project

    def get_internship(self) -> "Internship":
        """Get internship object."""
        if not self._internship:
            self._internship = Internship.objects.select_related("project__education").get(
                id=self.kwargs["parent_lookup_internship_id"]
            )
        return self._internship

    def perform_create(self, serializer) -> None:
        """Create model instance."""
        self.validate(serializer)
        serializer.save(internship=self.get_internship(), created_by=self.request.user)

    def perform_update(self, serializer) -> None:
        """Update model instance."""
        self.validate(serializer)
        serializer.save(internship=self.get_internship(), updated_by=self.request.user)

    def validate(self, serializer, *, check_is_approved: bool = False) -> None:
        """Validate model instance.

        :param serializer: Serializer instance.
        :param check_is_approved: If True, extra checks for is_approved are performed, as this cannot be updated
        """
        try:
            Model = serializer.Meta.model

            if serializer.instance:
                instance_data = self._get_instance_data_for_validation(serializer, exclude_fields=["internship"])
                instance_data.update(serializer.validated_data)

                if check_is_approved:
                    instance_data["is_approved"] = self.get_object().is_approved

                Model(internship=self.get_internship(), **instance_data).clean()
            else:
                data = serializer.validated_data.copy()
                if check_is_approved:
                    data["is_approved"] = self.get_object().is_approved
                Model(internship=self.get_internship(), **data).clean()
        except Exception as exc:
            raise ValidationError(str(exc)) from exc
