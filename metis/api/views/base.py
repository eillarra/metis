from http import HTTPStatus as status
from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models.deletion import ProtectedError
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from metis.models.rel.phone_numbers import PhoneNumber
from metis.utils.emails import validate_email_address


def get_validated_email(email: str) -> str:
    """Validate email address.

    :param email: Email address to validate.
    :returns: Validated email address in lowercase.
    :raises ValidationError: If email is invalid.
    """
    try:
        return validate_email_address(email)
    except ValueError as exc:
        raise ValidationError({"email": ["Invalid email address."]}) from exc


def invalid_request(message: str) -> ValidationError:
    """Build a 400 error in the API's ``{"detail": "..."}`` shape.

    :param message: The message shown to the user.
    :returns: The validation error.
    """
    return ValidationError({"detail": message})


def get_validated_id(value: object) -> int | None:
    """Parse an optional object id from request data.

    :param value: The raw value.
    :returns: The id, or None when the value is empty.
    :raises ValidationError: If the value is not a whole number above zero.
    """
    if value in (None, ""):
        return None
    text = str(value)
    try:
        # ASCII digits only: str.isdigit() also accepts "²", which int() refuses, and int() reads "١٢" as 12.
        number = int(text) if text.isascii() and text.isdigit() else None
    except ValueError:  # more digits than int() is willing to read
        number = None
    if not number:
        raise invalid_request(f"Invalid id: {value!r}.")
    return number


def get_validated_phone_number(number: object) -> str | None:
    """Validate an optional phone number.

    :param number: The raw phone number.
    :returns: The phone number, or None when not given.
    :raises ValidationError: If the phone number is invalid.
    """
    if number in (None, ""):
        return None
    if not isinstance(number, str):
        raise invalid_request("Invalid phone number")
    try:
        PhoneNumber.format_phone_number(number)
    except DjangoValidationError as exc:
        raise invalid_request("Invalid phone number") from exc
    return number


class ProtectedMixin:
    """Mixin to handle protected objects."""

    def destroy(self, request, *args, **kwargs):
        """Try destroying a model instance.

        If `PROTECT` has been set as `on_delete` for a foreign key,return a `403 Forbidden` response.
        """
        try:
            return super().destroy(request, *args, **kwargs)  # type: ignore
        except ProtectedError as e:
            message, _ = e.args
            return Response({"protected": [message]}, status=status.FORBIDDEN)


class BaseModelViewSet(ProtectedMixin, ModelViewSet):
    """Base viewset for all model viewsets."""

    def perform_create(self, serializer):
        """Create model instance."""
        self.validate(serializer)
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        """Update model instance."""
        self.validate(serializer)
        serializer.save(updated_by=self.request.user)

    def _get_instance_data_for_validation(self, serializer, exclude_fields: list[str] | None = None) -> dict[str, Any]:
        """Extract field data from an existing instance for validation.

        This helper method retrieves all non-auto fields from an existing model instance
        that are not already present in validated_data. This allows PATCH operations to
        validate with a complete set of field values.

        :param serializer: The DRF serializer containing the instance and validated data.
        :param exclude_fields: List of field names to exclude from the extracted data.
        :returns: Dictionary of field names to values from the instance.
        """
        exclude_fields = exclude_fields or []
        instance_data = {}
        Model = serializer.Meta.model

        for field in Model._meta.fields:
            # Skip auto fields (like id, created_at, updated_at)
            if field.auto_created or field.name in exclude_fields:
                continue

            # Only add fields that are not already in validated_data
            # This prevents overwriting serializer data with instance data
            if field.name not in serializer.validated_data:
                instance_data[field.name] = getattr(serializer.instance, field.name)

        return instance_data

    def validate(self, serializer) -> None:
        """Validate model instance."""
        try:
            Model = serializer.Meta.model

            # For updates, we need to merge validated_data with existing instance data
            # to ensure all required fields are present for validation
            if serializer.instance:
                instance_data = self._get_instance_data_for_validation(serializer)
                # Merge with validated data (validated_data takes precedence)
                instance_data.update(serializer.validated_data)
                Model(**instance_data).clean()
            else:
                # For creates, just use validated_data
                Model(**serializer.validated_data).clean()
        except Exception as exc:
            raise ValidationError(str(exc)) from exc

    @method_decorator(never_cache)
    def list(self, request, *args, **kwargs):
        """List model instances."""
        return super().list(request, *args, **kwargs)
