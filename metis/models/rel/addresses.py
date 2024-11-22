from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django_countries.fields import CountryField

from metis.services.mapbox import MapboxFeature

from ..base import CreateOrPassMixin


class AddressManager(CreateOrPassMixin, models.Manager):
    """Address manager."""


class Address(models.Model):
    """Reusable address model."""

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name="addresses")
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    address = models.CharField(max_length=160)
    city = models.CharField(max_length=40)
    postcode = models.CharField(max_length=16)
    country = CountryField()
    label = models.CharField(max_length=160, default="", blank=True)

    mapbox_feature = models.JSONField(null=True, blank=True)

    objects = AddressManager()

    class Meta:  # noqa: D106
        db_table = "metis_rel_address"

    def __str__(self) -> str:
        return self.full_address

    @property
    def feature(self) -> MapboxFeature | None:
        """The Mapbox feature for this address."""
        return MapboxFeature(self.mapbox_feature) if self.mapbox_feature else None

    @property
    def full_address(self) -> str:
        """The full address string."""
        return self.feature.full_address if self.feature else f"{self.address}, {self.postcode} {self.city}"


class AddressesMixin(models.Model):
    """Addresses mixin."""

    addresses = GenericRelation(Address)

    class Meta:  # noqa: D106
        abstract = True

    @property
    def all_addresses(self) -> list[str]:
        """All addresses for this object."""
        return [address.full_address for address in self.addresses.all()]
