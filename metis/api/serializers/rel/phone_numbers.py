from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from metis.models.rel.phone_numbers import PhoneNumber

from .base import NestedRelHyperlinkField, RelHyperlinkedField


class PhoneNumberSerializer(serializers.ModelSerializer):
    """Phone number serializer."""

    self = NestedRelHyperlinkField(view_name="v1:phone-number-detail")

    class Meta:  # noqa: D106
        model = PhoneNumber
        exclude = ("content_type", "object_id")

    def validate_number(self, value: str) -> str:
        """Reject unparseable numbers with a DRF 400 instead of a 500 from the model save.

        :param value: The raw number from the request.
        :returns: The validated number.
        :raises serializers.ValidationError: If the number cannot be parsed.
        """
        view = self.context.get("view")
        content_object = view.get_content_object() if hasattr(view, "get_content_object") else None
        country_code = getattr(content_object, "country_code", None) or "BE"

        try:
            PhoneNumber.format_phone_number(value, country_code)
        except DjangoValidationError as e:
            raise serializers.ValidationError("Invalid phone number") from e

        return value


class PhoneNumbersMixin(serializers.ModelSerializer):
    """Phone numbers mixin."""

    rel_phone_numbers = RelHyperlinkedField(view_name="v1:phone-number-list")
    phone_numbers = PhoneNumberSerializer(many=True, read_only=True)
