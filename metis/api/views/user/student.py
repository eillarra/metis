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

from metis.models.educations import Education
from metis.models.places import Contact, Place
from metis.models.rel.phone_numbers import PhoneNumber
from metis.models.rel.signatures import Signature
from metis.models.stages import Internship, Mentor, ProjectPlace, Student
from metis.models.users import User, find_user_by_email
from metis.utils.places import find_place_by_name_fuzzy, find_similar_places, search_places_for_student

from ...permissions import IsAuthenticated
from ...serializers import (
    AuthSignatureSerializer,
    AuthStudentSerializer,
    InternshipFullInertiaSerializer,
    PreplanningInternshipSerializer,
)
from ..base import get_validated_email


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

    def create(self, request, *args, **kwargs):
        """Create an internship place assignment with enhanced mentor/place selection."""
        data = request.data

        try:
            internship_id = data["internship_id"]
        except KeyError as exc:
            raise ValidationError("Missing required field: internship_id") from exc

        try:
            internship = self.get_queryset().select_related("student__user").get(id=internship_id)
        except Internship.DoesNotExist as exc:
            raise PermissionDenied("This internship does not belong to this user") from exc

        # Check if this is an existing place + mentor selection
        place_id = data.get("place_id")
        mentor_id = data.get("mentor_id")

        if place_id and mentor_id:
            # Scenario 1: Existing place + existing mentor
            try:
                place = Place.objects.get(id=place_id, education=internship.project.education)
                contact = Contact.objects.get(id=mentor_id, place=place)
                user = contact.user

                # Create mentor relationship
                mentor, _ = Mentor.objects.get_or_create(
                    internship=internship,
                    user=user,
                    is_primary=True,
                    defaults={"created_by": request.user},
                )

                # Create project place relationship
                internship.project_place, _ = ProjectPlace.objects.get_or_create(  # type: ignore
                    project=internship.project,
                    place=place,
                    defaults={"created_by": request.user},
                )

                internship.mentors.add(mentor)  # type: ignore
                internship.save()

                return Response(
                    self.serializer_class(internship, context={"request": request}).data, status=status.CREATED
                )

            except (Place.DoesNotExist, Contact.DoesNotExist) as exc:
                raise ValidationError("Invalid place or mentor selection") from exc

        elif place_id:
            # Scenario 2: Existing place + new mentor (requires mentor contact data)
            try:
                place_contact_name = data["place_contact_name"]
                place_contact_email = data["place_contact_email"]
            except KeyError as exc:
                raise ValidationError(f"Missing mentor contact data: {exc}") from exc

            # Reject malformed mentor emails before creating anything (raises DRF ValidationError).
            get_validated_email(place_contact_email)

            try:
                place = Place.objects.get(id=place_id, education=internship.project.education)

                # Create or find user for new mentor
                user = find_user_by_email(place_contact_email) or User.create_from_name_emails(
                    place_contact_name, [place_contact_email]
                )

                # Create mentor relationship
                mentor, _ = Mentor.objects.get_or_create(
                    internship=internship,
                    user=user,
                    is_primary=True,
                    defaults={"created_by": request.user},
                )

                # Add as contact to existing place
                Contact.objects.get_or_create(
                    place=place,
                    user=user,
                    is_admin=True,
                    defaults={"created_by": request.user},
                )

                # Add phone number if provided
                place_contact_phone_number = data.get("place_contact_phone_number")
                if place_contact_phone_number:
                    try:
                        PhoneNumber.objects.create_or_pass(  # type: ignore
                            content_object=place, number=place_contact_phone_number, type=PhoneNumber.MOBILE
                        )
                    except DjangoValidationError as e:
                        raise ValidationError("Invalid phone number") from e

                # Create project place relationship
                internship.project_place, _ = ProjectPlace.objects.get_or_create(  # type: ignore
                    project=internship.project,
                    place=place,
                    defaults={"created_by": request.user},
                )

                internship.mentors.add(mentor)  # type: ignore
                internship.save()

                return Response(
                    self.serializer_class(internship, context={"request": request}).data, status=status.CREATED
                )

            except Place.DoesNotExist as exc:
                raise ValidationError("Invalid place selection") from exc

        else:
            # Scenario 3: Create new place and new mentor
            place_name = data.get("place_name")
            place_address = data.get("place_address")
            place_contact_name = data.get("place_contact_name")
            place_contact_email = data.get("place_contact_email")
            place_contact_phone_number = data.get("place_contact_phone_number")

            # Check for required fields for new mentor and place
            for field in ["place_name", "place_address", "place_contact_name", "place_contact_email"]:
                if field not in data:
                    raise ValidationError(f"Field '{field}' is required for new place and mentor.")

            # Validate email is not empty
            if not place_contact_email or not place_contact_email.strip():
                raise ValidationError("A valid email address is required for the mentor.")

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
                raise ValidationError(str(e)) from e

        # Create contact for the mentor
        contact, created = Contact.objects.get_or_create(
            user=user,
            place=place,
            defaults={"created_by": request.user},
        )

        # Add phone number if provided
        if place_contact_phone_number:
            try:
                PhoneNumber.objects.create_or_pass(  # type: ignore
                    content_object=place, number=place_contact_phone_number, type=PhoneNumber.LANDLINE
                )
            except DjangoValidationError as e:
                raise ValidationError("Invalid phone number") from e

        # Create mentor relationship
        mentor, _ = Mentor.objects.get_or_create(
            internship=internship,
            user=user,
            is_primary=True,
            defaults={"created_by": request.user},
        )

        # Create project place relationship
        internship.project_place, _ = ProjectPlace.objects.get_or_create(  # type: ignore
            project=internship.project,
            place=place,
            defaults={"created_by": request.user},
        )

        internship.mentors.add(mentor)  # type: ignore
        internship.save()

        return Response(self.serializer_class(internship, context={"request": request}).data, status=status.CREATED)

    @method_decorator(never_cache)
    def list(self, request, *args, **kwargs) -> Response:
        """List internships for the current user."""
        return super().list(request, *args, **kwargs)

    @action(detail=False, methods=["get"])
    def search_places(self, request):
        """Search existing places for students to select from.

        :returns: Places matching the query for the education given via the
            ``education`` query parameter. When no education is provided, falls
            back to the first internship's education (backward compatible).
        """
        query = request.query_params.get("q", "")
        if not query or len(query) < 2:
            return Response({"results": []})

        education_code = request.query_params.get("education")
        if education_code:
            education = Education.objects.get(code=education_code)
        else:
            # Backward compatible fallback: derive education from first internship
            internship = self.get_queryset().first()
            if not internship:
                return Response({"results": []})
            education = internship.project.education

        results = search_places_for_student(query=query, education=education, limit=10)

        return Response({"results": results})
