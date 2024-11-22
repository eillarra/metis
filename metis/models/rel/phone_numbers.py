from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import models
from phonenumbers import PhoneNumberFormat, format_number, parse
from phonenumbers.phonenumberutil import NumberParseException

from ..base import CreateOrPassMixin


class PhoneNumberManager(CreateOrPassMixin, models.Manager):
    """Phone number manager."""


class PhoneNumber(models.Model):
    """A phone number."""

    MOBILE = "mobile"
    LANDLINE = "landline"
    TYPES = (
        (MOBILE, "Mobile"),
        (LANDLINE, "Landline"),
    )

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name="phone_numbers")
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    type = models.CharField(max_length=16, choices=TYPES)
    number = models.CharField(max_length=24)

    objects = PhoneNumberManager()

    class Meta:  # noqa: D106
        db_table = "metis_rel_phone_number"
        unique_together = ["content_type", "object_id", "number"]

    def __str__(self) -> str:
        return self.number

    def save(self, *args, **kwargs):
        """Validate and save the phone number."""
        try:
            country_code = self.content_object.country_code  # type: ignore
        except AttributeError:
            country_code = "BE"
        try:
            n = parse(self.number, country_code or "BE")
            self.number = format_number(n, PhoneNumberFormat.INTERNATIONAL)
        except NumberParseException as exc:
            raise ValidationError("Invalid phone number") from exc
        super().save(*args, **kwargs)


class PhoneNumbersMixin(models.Model):
    """Phone numbers mixin."""

    phone_numbers = GenericRelation(PhoneNumber)

    class Meta:  # noqa: D106
        abstract = True

    @property
    def all_phone_numbers(self) -> list[str]:
        """All phone numbers for this object."""
        return [phone_number.number for phone_number in self.phone_numbers.all()]
