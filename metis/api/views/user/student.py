from collections.abc import Mapping
from datetime import datetime
from http import HTTPStatus as status

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.mixins import CreateModelMixin, ListModelMixin, UpdateModelMixin
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from metis.models.places import Contact, Place
from metis.models.rel.phone_numbers import PhoneNumber
from metis.models.rel.signatures import Signature
from metis.models.stages import Internship, Mentor, ProjectPlace, Student
from metis.models.users import User, find_user_by_email
from metis.utils.emails import validate_email_address
from metis.utils.places import find_place_by_name_fuzzy, find_similar_places, search_places_for_student

from ...permissions import IsAuthenticated
from ...serializers import (
    AuthSignatureSerializer,
    AuthStudentSerializer,
    InternshipFullInertiaSerializer,
    PreplanningInternshipSerializer,
)


# Column sizes of Place.name, User.first_name and PhoneNumber.number: longer input would fail at the database.
MAX_NAME_LENGTH = 150
MAX_PLACE_NAME_LENGTH = 160
MAX_ADDRESS_LENGTH = 255
MAX_EMAIL_LENGTH = 254
MAX_EMAIL_LOCAL_PART_LENGTH = 64
MAX_PHONE_NUMBER_LENGTH = 24
MAX_ID_DIGITS = 18


def _invalid(message: str) -> ValidationError:
    """Build a 400 error in the API's ``{"detail": "..."}`` shape.

    :param message: The message shown to the user.
    :returns: The validation error.
    """
    return ValidationError({"detail": message})


def _parse_id(value: object) -> int | None:
    """Parse an optional object id from request data.

    :param value: The raw value.
    :returns: The id, or None when the value is empty.
    :raises ValidationError: If the value is not a whole number.
    """
    if value in (None, ""):
        return None
    text = str(value)
    if isinstance(value, bool) or not (text.isascii() and text.isdecimal()) or len(text) > MAX_ID_DIGITS:
        raise _invalid(f"Invalid id: {value!r}.")
    return int(text)


def _validate_text(value: object, message: str, max_length: int) -> str:
    """Validate a required text field.

    :param value: The raw value.
    :param message: The message shown when the value is missing, empty or too long.
    :param max_length: The longest accepted text.
    :returns: The stripped text.
    :raises ValidationError: If the value is not text, empty or too long.
    """
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > max_length:
        raise _invalid(message)
    return value.strip()


def _validate_email(email: object) -> str:
    """Validate the email address given for a new mentor.

    :param email: The raw email address.
    :returns: The validated, lowercased email address.
    :raises ValidationError: If the email address is missing or invalid.
    """
    try:
        email = validate_email_address(email)  # type: ignore[arg-type]
    except ValueError as exc:
        raise _invalid("A valid email address is required for the mentor.") from exc
    # Column sizes of the email address and, via the username derived from its local part, of the user.
    if len(email) > MAX_EMAIL_LENGTH or len(email.partition("@")[0]) > MAX_EMAIL_LOCAL_PART_LENGTH:
        raise _invalid("A valid email address is required for the mentor.")
    return email


def _validate_mentor_name(name: object) -> str:
    """Validate the name given for a new mentor.

    :param name: The raw name.
    :returns: The stripped name.
    :raises ValidationError: If the name is missing, empty or too long.
    """
    return _validate_text(name, "A name is required for the mentor.", MAX_NAME_LENGTH)


def _validate_phone_number(number: object) -> str | None:
    """Validate an optional phone number.

    :param number: The raw phone number.
    :returns: The phone number, or None when not given.
    :raises ValidationError: If the phone number is invalid.
    """
    if not number:
        return None
    if not isinstance(number, str):
        raise _invalid("Invalid phone number")
    try:
        formatted = PhoneNumber.format_phone_number(number)
    except DjangoValidationError as exc:
        raise _invalid("Invalid phone number") from exc
    if len(formatted) > MAX_PHONE_NUMBER_LENGTH:
        raise _invalid("Invalid phone number")
    return number


def _add_phone_number(place: Place, number: str, phone_type: str) -> None:
    """Add a phone number to a place, ignoring numbers it already has.

    :param place: The place.
    :param number: A validated phone number.
    :param phone_type: The phone number type.
    :raises ValidationError: If the phone number is invalid.
    """
    try:
        # Savepoint: a duplicate number must not poison the surrounding transaction.
        with transaction.atomic():
            PhoneNumber.objects.create(content_object=place, number=number, type=phone_type)
    except IntegrityError:
        pass  # the place already has this number
    except DjangoValidationError as exc:
        raise _invalid("Invalid phone number") from exc


class AuthStudentViewSet(ListModelMixin, GenericViewSet):
    queryset = Student.objects.all()
    pagination_class = None
    permission_classes = (IsAuthenticated,)
    serializer_class = AuthStudentSerializer

    @method_decorator(never_cache)
    def list(self, request, *args, **kwargs) -> Response:
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class AuthStudentSignatureViewSet(CreateModelMixin, ListModelMixin, GenericViewSet):
    queryset = Signature.objects.all()
    pagination_class = None
    permission_classes = (IsAuthenticated,)
    serializer_class = AuthSignatureSerializer

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)

    def perform_create(self, serializer):
        user_id = self.request.data["user"]

        if user_id != self.request.user.id:
            raise PermissionDenied("This student does not belong to this user")

        serializer.save(
            user=self.request.user,
            content_type_id=self.request.data["content_type"],
            object_id=self.request.data["object_id"],
        )

    @method_decorator(never_cache)
    def list(self, request, *args, **kwargs) -> Response:
        return super().list(request, *args, **kwargs)


class AuthStudentInternshipViewSet(UpdateModelMixin, ListModelMixin, GenericViewSet):
    queryset = Internship.objects.prefetch_related("project__education", "mentors__user", "updated_by")
    pagination_class = None
    permission_classes = (IsAuthenticated,)
    serializer_class = InternshipFullInertiaSerializer

    def get_queryset(self):
        """Internships for the current student."""
        return super().get_queryset().filter(student__user=self.request.user)

    def update(self, request, *args, **kwargs):
        """Update the start and end dates of the internship."""
        instance = self.get_object()
        data = request.data

        if not instance.education.configuration["student_can_update_dates"]:
            raise PermissionDenied("This education does not allow students to update dates")

        try:
            start_date = data["start_date"]
            end_date = data["end_date"]
        except KeyError as exc:
            raise ValidationError(f"Missing required fields: {exc}") from exc

        instance.start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        instance.end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        instance.save()

        return Response(self.serializer_class(instance, context={"request": request}).data, status=status.OK)

    @method_decorator(never_cache)
    def list(self, request, *args, **kwargs) -> Response:
        return super().list(request, *args, **kwargs)


class AuthStudentProposeInternshipPlaceViewSet(CreateModelMixin, ListModelMixin, GenericViewSet):
    """Endpoint so a user can manage or propose an internship place (when status is PREPLANNING)."""

    pagination_class = None
    permission_classes = (IsAuthenticated,)
    serializer_class = PreplanningInternshipSerializer

    def get_queryset(self):
        """Internships for the current user, optionally filtered by education.

        :returns: Internships in PREPLANNING status for the current user. When the
            ``education`` query parameter is provided, only internships for that
            education are returned.
        """
        education_code = self.request.query_params.get("education")
        qs = (
            Internship.objects.filter(student__user=self.request.user, status=Internship.PREPLANNING, is_approved=False)
            .select_related("project__education")
            .prefetch_related("project__periods")
        )
        if education_code:
            qs = qs.filter(project__education__code=education_code)
        return qs

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """Create an internship place assignment with enhanced mentor/place selection.

        All writes happen in one transaction, so a refused request leaves no partial records behind.
        """
        data = request.data
        if not isinstance(data, Mapping):
            raise _invalid("Invalid request body.")

        internship_id = _parse_id(data.get("internship_id"))
        if internship_id is None:
            raise _invalid("Missing required field: internship_id")

        try:
            internship = self.get_queryset().select_related("student__user").get(id=internship_id)
        except Internship.DoesNotExist as exc:
            raise PermissionDenied("This internship does not belong to this user") from exc

        # Check if this is an existing place + mentor selection
        place_id = _parse_id(data.get("place_id"))
        mentor_id = _parse_id(data.get("mentor_id"))

        # Validate before anything is created (new users are registered at UGent right away).
        place_contact_phone_number = _validate_phone_number(data.get("place_contact_phone_number"))

        if place_id is not None and mentor_id is not None:
            # Scenario 1: Existing place + existing mentor
            try:
                place = Place.objects.get(id=place_id, education=internship.project.education)
                contact = Contact.objects.get(id=mentor_id, place=place, is_mentor=True)
            except (Place.DoesNotExist, Contact.DoesNotExist) as exc:
                raise _invalid("Invalid place or mentor selection") from exc

            return self._assign_place(internship, place, contact.user)

        if place_id is not None:
            # Scenario 2: Existing place + new mentor (requires mentor contact data)
            try:
                place_contact_name = data["place_contact_name"]
                place_contact_email = data["place_contact_email"]
            except KeyError as exc:
                raise _invalid(f"Missing mentor contact data: {exc}") from exc

            # Reject malformed mentor data before creating anything.
            place_contact_name = _validate_mentor_name(place_contact_name)
            place_contact_email = _validate_email(place_contact_email)

            try:
                place = Place.objects.get(id=place_id, education=internship.project.education)
            except Place.DoesNotExist as exc:
                raise _invalid("Invalid place selection") from exc

            # Create or find user for new mentor
            user = find_user_by_email(place_contact_email) or User.create_from_name_emails(
                place_contact_name, [place_contact_email]
            )

            if place_contact_phone_number:
                _add_phone_number(place, place_contact_phone_number, PhoneNumber.MOBILE)

            return self._assign_place(internship, place, user, add_contact=True)

        # Scenario 3: Create new place and new mentor
        # Check for required fields for new mentor and place
        for field in ["place_name", "place_address", "place_contact_name", "place_contact_email"]:
            if field not in data:
                raise _invalid(f"Field '{field}' is required for new place and mentor.")

        place_name = _validate_text(data["place_name"], "A name is required for the place.", MAX_PLACE_NAME_LENGTH)
        # Optional in the form: it only helps to recognise an existing place.
        place_address = data["place_address"] or ""
        if not isinstance(place_address, str) or len(place_address.strip()) > MAX_ADDRESS_LENGTH:
            raise _invalid("The address of the place is invalid.")
        place_contact_name = _validate_mentor_name(data["place_contact_name"])
        place_contact_email = _validate_email(data["place_contact_email"])

        try:
            # Check if the place already exists
            existing_place_result = find_similar_places(
                place_name, place_address, place_contact_email, internship.project.education
            )

            if existing_place_result:
                # Place found, use existing place but create new mentor
                place = existing_place_result[0]
                user = find_user_by_email(place_contact_email) or User.create_from_name_emails(
                    place_contact_name, [place_contact_email]
                )
            else:
                # Create new place only if no similar places found
                user = find_user_by_email(place_contact_email) or User.create_from_name_emails(
                    place_contact_name, [place_contact_email]
                )
                place = find_place_by_name_fuzzy(place_name, internship.project.education)

                if place is None:
                    try:
                        # Savepoint: the failed insert must not poison the surrounding
                        # transaction, otherwise the re-fetch below would also fail.
                        with transaction.atomic():
                            place = Place.objects.create(
                                name=place_name,
                                code=place_name,
                                education=internship.project.education,
                                created_by=request.user,
                            )
                    except IntegrityError:
                        # A concurrent request created the same place between the
                        # fuzzy lookup and the insert (unique on education + code).
                        place = Place.objects.get(education=internship.project.education, code=place_name)

        except ValueError as e:
            raise _invalid(str(e)) from e

        if place_contact_phone_number:
            _add_phone_number(place, place_contact_phone_number, PhoneNumber.LANDLINE)

        return self._assign_place(internship, place, user, add_contact=True)

    def _assign_place(self, internship: Internship, place: Place, user: User, *, add_contact: bool = False) -> Response:
        """Assign the place to the internship, with the user as its primary mentor.

        :param internship: The student's preplanning internship.
        :param place: The chosen place.
        :param user: The mentor.
        :param add_contact: Link the mentor to the place as a contact when they are not one yet.
        :returns: The serialized internship.
        :raises ValidationError: If the user is a student of the project, or a contact who can't mentor.
        """
        if Student.objects.filter(project=internship.project, user=user).exists():
            raise _invalid("A student of this project cannot be a mentor.")

        if add_contact:
            # Admin rights are granted by the education office only, never through a student's proposal.
            contact, _ = Contact.objects.get_or_create(
                place=place,
                user=user,
                defaults={"created_by": self.request.user},
            )
            if not contact.is_mentor:
                raise _invalid("This contact cannot be a mentor for this place.")

        # The (internship, user) pair is unique: an existing non-primary mentor is promoted, not re-created.
        mentor, _ = Mentor.objects.get_or_create(
            internship=internship,
            user=user,
            defaults={"is_primary": True, "created_by": self.request.user},
        )
        if not mentor.is_primary:
            mentor.is_primary = True
            mentor.save()
        # A proposal replaces the earlier primary mentor.
        internship.mentors.filter(is_primary=True).exclude(pk=mentor.pk).update(is_primary=False)  # type: ignore

        # Create project place relationship
        internship.project_place, _ = ProjectPlace.objects.get_or_create(  # type: ignore
            project=internship.project,
            place=place,
            defaults={"created_by": self.request.user},
        )
        internship.save()

        return Response(
            self.serializer_class(internship, context={"request": self.request}).data, status=status.CREATED
        )

    @method_decorator(never_cache)
    def list(self, request, *args, **kwargs) -> Response:
        """List internships for the current user."""
        return super().list(request, *args, **kwargs)

    @action(detail=False, methods=["get"])
    def search_places(self, request):
        """Search existing places for students to select from.

        :returns: Places matching the query, for the education of one of the user's
            preplanning internships (narrowed by the ``education`` query parameter).
            Empty when the user has no such internship there.
        """
        query = request.query_params.get("q", "")
        if not query or len(query) < 2:
            return Response({"results": []})

        # Scoped to the user's own preplanning internships, also when the ``education`` parameter is given.
        internship = self.get_queryset().first()
        if not internship:
            return Response({"results": []})
        education = internship.project.education

        results = search_places_for_student(query=query, education=education, limit=10)

        return Response({"results": results})
