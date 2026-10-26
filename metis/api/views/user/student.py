from datetime import datetime
from http import HTTPStatus as status

from django.db import IntegrityError, transaction
from django.db.models import Q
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
from metis.models.users import User, find_mailbox_users
from metis.utils.emails import split_mailbox, validate_email_address
from metis.utils.names import name_words
from metis.utils.places import find_place_by_name_fuzzy, find_similar_places, search_places_for_student

from ...permissions import IsAuthenticated
from ...serializers import (
    AuthSignatureSerializer,
    AuthStudentSerializer,
    InternshipFullInertiaSerializer,
    PreplanningInternshipSerializer,
)
from ..base import get_validated_id, get_validated_phone_number, invalid_request


# The longest name whose first and last name fit in a user.
MAX_MENTOR_NAME_LENGTH = 150


def _validate_mentor_name(name: object) -> None:
    """Validate the name given for a new mentor.

    :param name: The raw name.
    :raises ValidationError: If the name is missing, has no word longer than an initial, or is too long.
    """
    if not isinstance(name, str) or not name.strip():
        raise invalid_request("A name is required for the mentor.")

    if not any(len(word) > 1 or not word.isascii() for word in name_words(name)):
        raise invalid_request("A name with more than an initial is required for the mentor.")

    if len(name.strip()) > MAX_MENTOR_NAME_LENGTH:
        raise invalid_request("The name of the mentor is too long.")


def _validate_mentor_email(email: object) -> str:
    """Validate the email address given for a new mentor.

    :param email: The raw email address.
    :returns: The normalized address.
    :raises ValidationError: If the address is missing or invalid.
    """
    try:
        if not isinstance(email, str):
            raise ValueError(email)

        email = validate_email_address(email)
        split_mailbox(email)
    except ValueError as exc:
        raise invalid_request("A valid email address is required for the mentor.") from exc

    return email


def _find_or_create_mentor(name: str, email: str) -> User:
    """Find or create the user of a mentor that a student proposes by name and email address.

    :param name: The validated name.
    :param email: The validated email address.
    :returns: The user (see `User.find_or_create_from_name_email`).
    :raises ValidationError: If several people who use the email address have the name.
    """
    try:
        return User.find_or_create_from_name_email(name, email)
    except ValueError as exc:
        raise invalid_request(str(exc)) from exc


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
        internship_id = get_validated_id(data.get("internship_id"))

        if internship_id is None:
            raise invalid_request("Missing required field: internship_id")

        try:
            internship = self.get_queryset().select_related("student__user").get(id=internship_id)
        except Internship.DoesNotExist as exc:
            raise PermissionDenied("This internship does not belong to this user") from exc

        # Check if this is an existing place + mentor selection
        place_id = get_validated_id(data.get("place_id"))
        mentor_id = get_validated_id(data.get("mentor_id"))

        # Validate before anything is created, so a bad request is refused up front.
        place_contact_phone_number = get_validated_phone_number(data.get("place_contact_phone_number"))

        if place_id and mentor_id:
            # Scenario 1: Existing place + existing mentor
            try:
                place = Place.objects.get(id=place_id, education=internship.project.education)
                contact = Contact.objects.get(id=mentor_id, place=place, is_mentor=True)
            except (Place.DoesNotExist, Contact.DoesNotExist) as exc:
                raise invalid_request("Invalid place or mentor selection") from exc

            return self._assign_place(internship, place, contact.user)

        if place_id:
            # Scenario 2: Existing place + new mentor (requires mentor contact data)
            try:
                place_contact_name = data["place_contact_name"]
                place_contact_email = data["place_contact_email"]
            except KeyError as exc:
                raise invalid_request(f"Missing mentor contact data: {exc}") from exc

            _validate_mentor_name(place_contact_name)
            place_contact_email = _validate_mentor_email(place_contact_email)

            try:
                place = Place.objects.get(id=place_id, education=internship.project.education)
            except Place.DoesNotExist as exc:
                raise invalid_request("Invalid place selection") from exc

            user = _find_or_create_mentor(place_contact_name, place_contact_email)

            if place_contact_phone_number:
                PhoneNumber.objects.create_or_pass(
                    content_object=place, number=place_contact_phone_number, type=PhoneNumber.MOBILE
                )

            return self._assign_place(internship, place, user, add_contact=True)

        # Scenario 3: Create new place and new mentor
        place_name = data.get("place_name")
        place_address = data.get("place_address")
        place_contact_name = data.get("place_contact_name")
        place_contact_email = data.get("place_contact_email")

        # Check for required fields for new mentor and place
        for field in ["place_name", "place_address", "place_contact_name", "place_contact_email"]:
            if field not in data:
                raise invalid_request(f"Field '{field}' is required for new place and mentor.")

        _validate_mentor_name(place_contact_name)
        place_contact_email = _validate_mentor_email(place_contact_email)

        try:
            # Check if the place already exists
            existing_place_result = find_similar_places(
                place_name, place_address, place_contact_email, internship.project.education
            )

            if existing_place_result:
                # Place found, use existing place but create new mentor
                place = existing_place_result[0]
                user = _find_or_create_mentor(place_contact_name, place_contact_email)
            else:
                # Create new place only if no similar places found
                user = _find_or_create_mentor(place_contact_name, place_contact_email)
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
            raise invalid_request(str(e)) from e

        if place_contact_phone_number:
            PhoneNumber.objects.create_or_pass(
                content_object=place, number=place_contact_phone_number, type=PhoneNumber.LANDLINE
            )

        return self._assign_place(internship, place, user, add_contact=True)

    def _assign_place(self, internship: Internship, place: Place, user: User, *, add_contact: bool = False) -> Response:
        """Assign the place to the internship, with the user as its primary mentor.

        :param internship: The student's preplanning internship.
        :param place: The chosen place.
        :param user: The mentor.
        :param add_contact: Link the mentor to the place as a contact when they are not one yet.
        :returns: The serialized internship.
        :raises ValidationError: If the user, or someone who uses their mailbox, is a student of the project, or if the
            user is a contact who can't mentor.
        """
        # Whoever uses the mentor's mailbox gets the mentor's emails, under any name.
        mailbox_users = find_mailbox_users(user.email, *user.emailaddress_set.values_list("email", flat=True))

        if Student.objects.filter(Q(user=user) | Q(user__in=mailbox_users), project=internship.project).exists():
            raise invalid_request("A student of this project cannot be a mentor.")

        if add_contact:
            # Admin rights are granted by the education office only, never through a student's proposal.
            contact, _ = Contact.objects.get_or_create(
                place=place,
                user=user,
                defaults={"created_by": self.request.user},
            )
            if not contact.is_mentor:
                raise invalid_request("This contact cannot be a mentor for this place.")

        # The (internship, user) pair is unique: an existing non-primary mentor is promoted, not re-created.
        mentor, _ = Mentor.objects.get_or_create(
            internship=internship,
            user=user,
            defaults={"is_primary": True, "created_by": self.request.user},
        )
        if not mentor.is_primary:
            mentor.is_primary = True
            mentor.save()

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
