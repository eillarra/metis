from typing import TYPE_CHECKING

from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from modeltranslation.translator import TranslationOptions

from metis.services.form_builder.custom_forms import CustomForm

from .base import BaseModel, TagsMixin
from .rel import (
    AddressesMixin,
    FilesMixin,
    InfoSheetsMixin,
    LinksMixin,
    PhoneNumbersMixin,
    RemarksMixin,
    TextEntriesMixin,
    append_files_tags,
    append_remarks_tags,
)


if TYPE_CHECKING:
    from .educations import Education
    from .users import User


def get_place_tags(obj: Place, *, type: str = "all") -> list[str]:
    """For an internship, process the tags.

    :param obj: An instance of the Place class.
    :param type: The type of tags to process.
    :returns: A list of tags.
    """
    tags = obj.tags

    # files
    if type in {"all", "files"}:
        tags = append_files_tags(obj, tags=tags)

    # remarks
    if type in {"all", "remarks"}:
        tags = append_remarks_tags(obj, tags=tags)

    return list(set(tags))


class PlaceLocation(BaseModel):
    """Place locations are used to group places for a education."""

    education = models.ForeignKey("metis.Education", related_name="place_locations", on_delete=models.CASCADE)
    code = models.CharField(max_length=160)
    name = models.CharField(max_length=160)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:  # noqa: D106
        db_table = "metis_education_place_locations"
        unique_together = ["education", "code"]
        ordering = ["education", "position", "name"]

    def __str__(self) -> str:
        return self.name


class PlaceType(BaseModel):
    """Place types are used to group places for a education."""

    education = models.ForeignKey("metis.Education", related_name="place_types", on_delete=models.CASCADE)
    name = models.CharField(max_length=160)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:  # noqa: D106
        db_table = "metis_education_place_types"
        unique_together = ["education", "name"]
        ordering = ["education", "position", "name"]

    def __str__(self) -> str:
        return self.name


class PlaceTypeTranslationOptions(TranslationOptions):
    """Translation options for PlaceType."""

    fields = ("name",)


class PlaceManager(models.Manager):
    """Custom manager for the Place model."""

    def get_queryset(self, *, prefetch_related: bool = False) -> models.QuerySet[Place]:
        """Get the queryset for the Place model.

        :param prefetch_related: If True, load the relations ``PlaceSerializer`` reads.
        :returns: A queryset of places.
        """
        queryset = super().get_queryset()

        if not prefetch_related:
            return queryset

        return queryset.select_related("education", "updated_by", "parent").prefetch_related(
            "contacts__user__emailaddress_set",
            "contacts__updated_by",
            "addresses",
            "phone_numbers",
            "info_sheets",
        )


class Place(
    AddressesMixin,
    FilesMixin,
    InfoSheetsMixin,
    PhoneNumbersMixin,
    LinksMixin,
    RemarksMixin,
    TagsMixin,
    TextEntriesMixin,
    BaseModel,
):
    """Places where internships can be done.

    This collection of places is specific to each education, so are the contacts and remarks.
    """

    education = models.ForeignKey("metis.Education", related_name="places", on_delete=models.PROTECT)
    location = models.ForeignKey(
        "metis.PlaceLocation", related_name="places", on_delete=models.SET_NULL, null=True, blank=True
    )
    type = models.ForeignKey("metis.PlaceType", related_name="places", on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=160)
    code = models.CharField(max_length=160)
    parent = models.ForeignKey("self", related_name="children", on_delete=models.SET_NULL, null=True, blank=True)
    is_umbrella = models.BooleanField(default=False)
    is_flagged = models.BooleanField(default=False)
    default_language = models.CharField(max_length=2, default="nl")

    objects = PlaceManager()

    class Meta:  # noqa: D106
        db_table = "metis_education_places"
        ordering = ["education", "code"]
        unique_together = ("education", "code")

    def clean(self) -> None:
        """Validate that the parent and type are in the same education, and the umbrella rules hold.

        :raises ValidationError: If the place would break one of the rules.
        """
        if self.parent and self.parent.education != self.education:
            raise ValidationError("Parent place must be in the same education.")
        if self.location and self.location.education != self.education:
            raise ValidationError("Place location must be in the same education.")
        if self.type and self.type.education != self.education:
            raise ValidationError("Place type must be in the same education.")
        if self.parent_id and self.pk and self.parent_id == self.pk:
            raise ValidationError("A place cannot be its own umbrella place.")
        if self.parent_id and self.parent.parent_id:
            raise ValidationError("An umbrella place cannot have an umbrella place of its own.")
        if self.parent_id and self.pk and self.children.exists():
            raise ValidationError("A place with member places cannot be a member place itself.")
        if self.parent_id and not self.parent.is_umbrella:
            raise ValidationError("The parent place must be marked as an umbrella.")
        if self.is_umbrella and self.parent_id:
            raise ValidationError("An umbrella place cannot be a member place.")
        if self.is_umbrella and self.pk and self.project_place_set.exists():
            raise ValidationError("An umbrella place cannot be offered to a project.")
        if self.pk and not self.is_umbrella and self.children.exists():
            raise ValidationError("A place with member places must be marked as an umbrella.")
        # Only guard becoming an umbrella: places that were already marked as one keep
        # their legacy contacts, so unrelated edits of them stay possible.
        if (
            self.is_umbrella
            and self.pk
            and not Place.objects.filter(pk=self.pk, is_umbrella=True).exists()
            and self.contacts.filter(models.Q(is_admin=False) | models.Q(is_mentor=True)).exists()
        ):
            raise ValidationError(
                "A place can only become an umbrella place when all its contacts are admins and no mentors."
            )

    @classmethod
    def update_tags(cls, place: Place, *, type: str = "all") -> None:
        """Update tags for a place, without calling clean() on the model."""
        tags = get_place_tags(place, type=type)
        cls.objects.filter(id=place.id).update(tags=tags)

    def __str__(self) -> str:
        return self.name

    def can_be_managed_by(self, user) -> bool:
        """Check if the user can manage this place."""
        return self.education.can_be_managed_by(user) or self.user_is_admin(user)

    def get_custom_form(self) -> CustomForm | None:
        """Get the custom form for the place."""
        return self.education.configuration["places"]["form"]

    def get_office_url(self) -> str:
        """Get the URL to the office view of the place (redirects to latest project)."""
        return reverse("place_office_redirect", args=[self.pk])

    def user_is_admin(self, user: User) -> bool:
        """Check if the user is admin for this place.

        :param user: The user to check.
        :returns: True when the user is an admin contact of the place.
        """
        return self.admins.filter(user=user).exists()

    @property
    def admins(self) -> models.QuerySet:
        """The admin contacts for the place."""
        return self.contacts.filter(is_admin=True)  # type: ignore


def find_place_by_name(name: str, education: Education) -> Place | None:
    """Find a place by name."""
    try:
        return Place.objects.get(name=name, education=education)
    except Place.DoesNotExist:
        return None


class Contact(PhoneNumbersMixin, RemarksMixin, BaseModel):
    """Contact information for a place.

    Contacts can have administrative rights for a place for an education (`is_admin`).
    Contacts can also be designed as mentors. These mentors can be then assigned to specific internships.
    Contacts that are no admin or mentor have limited read-only access to the place information.
    """

    place = models.ForeignKey("metis.Place", related_name="contacts", on_delete=models.CASCADE)
    user = models.ForeignKey("metis.User", related_name="contact_set", on_delete=models.CASCADE)
    is_admin = models.BooleanField(default=False)
    is_mentor = models.BooleanField(default=True)

    class Meta:  # noqa: D106
        db_table = "metis_education_contacts"
        unique_together = ("place", "user")

    def __str__(self) -> str:
        return f"{self.user} ({self.place.code})"

    def clean(self) -> None:
        """Validate that a contact of an umbrella place is an admin and no mentor.

        An umbrella place groups member places and its contacts manage the group, so
        they are admins and do not mentor internships themselves.

        :raises ValidationError: If the contact is no admin of, or a mentor of, an umbrella place.
        """
        if not (self.place_id and self.place.is_umbrella):
            return
        if not self.is_admin:
            raise ValidationError("A contact of an umbrella place must be an admin.")
        if self.is_mentor:
            raise ValidationError("A contact of an umbrella place cannot be a mentor.")

    def can_be_managed_by(self, user) -> bool:
        """Check if the user can manage this contact."""
        return self.place.can_be_managed_by(user)

    @property
    def country_code(self) -> str | None:
        """The country of the place."""
        try:
            return self.place.addresses.first().country.code
        except AttributeError:
            return None

    @property
    def education(self) -> Education:
        """The education of the place."""
        return self.place.education
