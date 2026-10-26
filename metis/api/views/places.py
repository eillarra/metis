from http import HTTPStatus as status
from typing import TYPE_CHECKING

from allauth.account.models import EmailAddress
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Prefetch
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import SearchFilter
from rest_framework.response import Response

from metis.models import Contact, InfoSheet, Place, find_user_by_email
from metis.services.contacts import invite_contact, schedule_contact_welcome_email
from metis.services.graph import GraphAPI, register_emails_at_ugent
from metis.services.places import set_member_places

from ..permissions import IsEducationOfficeMember, IsPlaceAdmin
from ..serializers import ContactSerializer, PlaceSerializer
from .base import BaseModelViewSet, get_validated_email, get_validated_id, invalid_request
from .educations import EducationNestedModelViewSet


if TYPE_CHECKING:
    from metis.models.educations import Education


class PlaceViewSet(EducationNestedModelViewSet):
    """API endpoint for managing places."""

    queryset = Place.objects.select_related("updated_by", "parent").prefetch_related(
        "education",
        "contacts__user",
        "contacts__updated_by",
        "addresses",
        "phone_numbers",
        "info_sheets",
        Prefetch("children", queryset=Place.objects.select_related("location")),
    )
    pagination_class = None
    permission_classes = [IsEducationOfficeMember]
    serializer_class = PlaceSerializer

    filter_backends = (SearchFilter,)
    search_fields = ("name", "code")

    def get_serializer_context(self):
        """Ask the serializer for the member places, for the education office."""
        context = super().get_serializer_context()
        context["with_children"] = True
        return context

    @action(detail=True, methods=["post"])
    def invite(self, request, *args, **kwargs):
        """Invite contacts to place."""
        raw_flags = request.data.get("data") or {}
        if not isinstance(raw_flags, dict):
            raise invalid_request("The contact flags must be given as an object.")
        flags = {key: raw_flags[key] for key in ("is_admin", "is_mentor") if key in raw_flags}
        if any(not isinstance(value, bool) for value in flags.values()):
            raise invalid_request("The contact flags must be booleans.")

        contact = invite_contact(
            self.get_object(),
            name=request.data.get("name"),
            emails=request.data.get("emails") or [],
            by=request.user,
            project_id=request.data.get("project_id", None),
            flags=flags,
        )

        return Response(ContactSerializer(contact, context={"request": request}).data, status=status.CREATED)

    @action(detail=True, methods=["post"])
    def members(self, request, *args, **kwargs):
        """Link and unlink the member places of an umbrella place in one transaction.

        :param request: The request with the place ids to ``add`` and to ``remove``.
        :returns: The umbrella place with its updated member places.
        """
        umbrella = self.get_object()

        set_member_places(
            umbrella,
            self._get_place_ids(request.data.get("add")),
            self._get_place_ids(request.data.get("remove")),
            by=request.user,
        )

        # Reload so the response lists the member places as they are now, not as they
        # were prefetched before the transaction.
        umbrella = self.get_queryset().get(pk=umbrella.pk)
        return Response(self.get_serializer(umbrella).data)

    def _get_place_ids(self, value: object) -> list[int]:
        """Read a list of place ids from the request payload.

        :param value: The raw ``add`` or ``remove`` value.
        :returns: The unique place ids, in the order given.
        :raises ValidationError: If the value is not a list of valid ids.
        """
        if value in (None, ""):
            return []
        if not isinstance(value, list):
            raise invalid_request("The place ids must be given as a list.")

        place_ids = []

        for item in value:
            place_id = get_validated_id(item)
            if place_id is None:
                raise invalid_request("Invalid place id.")
            place_ids.append(place_id)

        return list(dict.fromkeys(place_ids))

    @action(detail=True, methods=["post"], permission_classes=[IsEducationOfficeMember | IsPlaceAdmin])
    def info_sheet(self, request, *args, **kwargs):
        """Update the info sheet for the place."""
        place = self.get_object()
        form_definition = place.get_custom_form()
        data = request.data.get("data", {})

        if form_definition:
            from metis.services.form_builder.custom_forms import validate_form_response

            try:
                data = validate_form_response(form_definition, data)
            except ValueError as exc:
                raise ValidationError({"data": str(exc)}) from exc

        InfoSheet.objects.update_or_create(
            content_type=ContentType.objects.get_for_model(Place),
            object_id=place.id,
            defaults={
                "data": data,
                "updated_by": request.user,
            },
        )

        return Response(PlaceSerializer(place, context={"request": request}).data, status=status.OK)


class PlaceNestedModelViewSet(BaseModelViewSet):
    """Base viewset for place child models."""

    _place = None

    def get_queryset(self):
        """Get queryset for place child models."""
        return super().get_queryset().filter(place=self.get_place())

    def get_education(self) -> Education:
        """Get education from place object."""
        return self.get_place().education

    def get_place(self) -> Place:
        """Get place object."""
        if not self._place:
            self._place = Place.objects.select_related("education").get(id=self.kwargs["parent_lookup_place_id"])
        return self._place

    def perform_create(self, serializer) -> None:
        """Create model instance."""
        self.validate(serializer)
        serializer.save(place=self.get_place(), created_by=self.request.user)

    def perform_update(self, serializer) -> None:
        """Update model instance."""
        self.validate(serializer)
        serializer.save(place=self.get_place(), updated_by=self.request.user)

    def validate(self, serializer) -> None:
        """Validate model instance."""
        try:
            Model = serializer.Meta.model

            if serializer.instance:
                instance_data = self._get_instance_data_for_validation(serializer, exclude_fields=["place"])
                instance_data.update(serializer.validated_data)
                Model(place=self.get_place(), **instance_data).clean()
            else:
                Model(place=self.get_place(), **serializer.validated_data).clean()
        except DjangoValidationError as exc:
            # Keep the API's ``{"detail": "..."}`` error shape for rule violations.
            raise invalid_request(" ".join(exc.messages)) from exc
        except Exception as exc:
            raise ValidationError(str(exc)) from exc


class ContactViewSet(PlaceNestedModelViewSet):
    """API endpoint for managing contacts."""

    queryset = Contact.objects.prefetch_related("user__emailaddress_set").select_related("user")
    pagination_class = None
    permission_classes = (IsEducationOfficeMember,)
    serializer_class = ContactSerializer

    def _check_email_exists(self, email) -> None:
        existing_user = find_user_by_email(email)

        if existing_user and existing_user != self.get_object().user:
            raise ValidationError({"email": [f"Email is already in use by: {existing_user}."]})

        if existing_user:
            raise ValidationError({"email": ["Email already exists for this contact."]})

    def _save_contact_email(self, email: str) -> None:
        if "++" not in email:
            # only register emails that we haven't intentionally hacked
            try:
                register_emails_at_ugent([email])
            except ValueError as exc:
                raise ValidationError({"email": [str(exc)]}) from exc

        EmailAddress.objects.create(user=self.get_object().user, email=email, verified=True, primary=False)

    def _make_email_primary(self, email: str) -> None:
        user = self.get_object().user
        user.email = email
        user.save()
        EmailAddress.objects.filter(user=user).update(primary=False)
        EmailAddress.objects.filter(user=user, email=email).update(primary=True)

    @action(detail=True, methods=["post"])
    def invite(self, request, *args, **kwargs):
        """Invite contact to place."""
        contact = self.get_object()
        schedule_contact_welcome_email(contact, request.data.get("project_id", None))

        if GraphAPI.user_invitation_expired(contact.user) or GraphAPI.user_is_inactive(contact.user):
            emails = list(contact.user.emailaddress_set.values_list("email", flat=True))
            register_emails_at_ugent(emails)

        return Response(status=status.NO_CONTENT)

    @action(detail=True, methods=["post"])
    def add_email(self, request, *args, **kwargs):
        """Add an email to a contact."""
        email = get_validated_email(request.data.get("email"))
        self._check_email_exists(email)
        self._save_contact_email(email)

        if request.data.get("primary", False):
            self._make_email_primary(email)

        return Response(ContactSerializer(self.get_object(), context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def delete_email(self, request, *args, **kwargs):
        """Delete an email from a contact, only if it is not the primary one."""
        email = get_validated_email(request.data.get("email"))
        user = self.get_object().user

        if user.email == email:
            raise ValidationError({"email": ["Cannot delete primary email address."]})

        EmailAddress.objects.filter(user=user, email=email).delete()
        return Response(status=status.NO_CONTENT)

    @action(detail=True, methods=["post"])
    def change_primary_email(self, request, *args, **kwargs):
        """Change the primary email for a contact."""
        email = get_validated_email(request.data.get("email"))

        if not EmailAddress.objects.filter(user=self.get_object().user, email=email).exists():
            raise ValidationError({"email": ["Email does not exist for this contact."]})

        self._make_email_primary(email)
        return Response(ContactSerializer(self.get_object(), context={"request": request}).data)
