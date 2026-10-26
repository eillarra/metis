from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.utils import IntegrityError
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.mixins import RetrieveModelMixin
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from metis.models import Education, Student

from ..permissions import IsManager
from ..serializers import EducationSerializer, ProgramSerializer, StudentSerializer
from .base import BaseModelViewSet, invalid_request


class EducationViewSet(RetrieveModelMixin, GenericViewSet):
    """API endpoint for managing educations."""

    queryset = Education.objects.select_related("updated_by", "faculty")
    permission_classes = (IsManager,)
    serializer_class = EducationSerializer

    @method_decorator(never_cache)
    def retrieve(self, request, *args, **kwargs):
        """Return the education."""
        return super().retrieve(request, *args, **kwargs)

    @action(detail=True, pagination_class=None)
    @method_decorator(never_cache)
    def programs(self, request, *args, **kwargs):
        """Return all programs of the education."""
        programs = self.get_object().programs.prefetch_related("blocks__updated_by", "updated_by")
        return Response(ProgramSerializer(programs, many=True, context={"request": request}).data)

    @action(detail=True, pagination_class=None, url_path="student-users")
    @method_decorator(never_cache)
    def student_users(self, request, *args, **kwargs):
        """Return all student users of the education."""
        students = (
            Student.objects.filter(user=self.request.user, project__education=self.get_object())
            .prefetch_related("project__education", "block__internships")
            .distinct()
        )
        return Response(StudentSerializer(students, many=True, context={"request": request}).data)


class EducationNestedModelViewSet(BaseModelViewSet):
    """Base viewset for education child models."""

    _education = None

    def get_queryset(self):
        """Get queryset for education child models."""
        return super().get_queryset().filter(education=self.get_education())

    def get_education(self) -> Education:
        """Get education object."""
        if not self._education:
            self._education = Education.objects.get(id=self.kwargs["parent_lookup_education_id"])
        return self._education

    def perform_create(self, serializer) -> None:
        """Create model instance.

        :raises ValidationError: If a uniqueness constraint is violated at insert time
            (race window between :meth:`validate` and the INSERT).
        """
        self.validate(serializer)
        try:
            serializer.save(education=self.get_education(), created_by=self.request.user)
        except IntegrityError as exc:
            raise ValidationError(str(exc)) from exc

    def perform_update(self, serializer) -> None:
        """Update model instance.

        :raises ValidationError: If a uniqueness constraint is violated at update time.
        """
        self.validate(serializer)
        try:
            serializer.save(education=self.get_education(), updated_by=self.request.user)
        except IntegrityError as exc:
            raise ValidationError(str(exc)) from exc

    def validate(self, serializer) -> None:
        """Validate model instance, including uniqueness constraints.

        Builds a transient model instance from serializer data and runs both
        :meth:`~django.db.models.Model.clean` (model-level cross-field validation)
        and :meth:`~django.db.models.Model.validate_unique` (DB-backed uniqueness
        checks). For updates the existing primary key is carried over so that
        :meth:`validate_unique` excludes the row being updated from its lookup.
        """
        try:
            Model = serializer.Meta.model

            if serializer.instance:
                instance_data = self._get_instance_data_for_validation(serializer, exclude_fields=["education"])
                instance_data.update(serializer.validated_data)
                instance = Model(education=self.get_education(), **instance_data)
                # Mark as a persisted row so validate_unique skips the
                # primary-key self-collision check and excludes self from
                # unique_together lookups (Django only does so when
                # ``_state.adding`` is False).
                instance.pk = serializer.instance.pk
                instance._state.adding = False
            else:
                instance = Model(education=self.get_education(), **serializer.validated_data)

            instance.clean()
            instance.validate_unique()
        except DjangoValidationError as exc:
            # Keep the API's ``{"detail": "..."}`` error shape for rule violations.
            raise invalid_request(" ".join(exc.messages)) from exc
        except Exception as exc:
            raise ValidationError(str(exc)) from exc

    @method_decorator(never_cache)
    def retrieve(self, request, *args, **kwargs):
        """Return the education."""
        return super().retrieve(request, *args, **kwargs)
