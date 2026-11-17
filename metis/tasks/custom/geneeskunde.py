import logging

from allauth.account.models import EmailAddress
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils.crypto import get_random_string
from huey import crontab
from huey.contrib.djhuey import db_periodic_task

from metis.models import Internship, Student, User
from metis.models.rel import Address, PhoneNumber
from metis.services.sparta import Lacedeamon
from metis.services.sparta.models import SpartaStudent
from metis.utils.emails import InvalidEmailError, validate_email_address


logger = logging.getLogger(__name__)


SPARTA_PROJECTS = {
    "2024": (8, 8, 5, 33),
    "2025": (14, 8, 5, 49),
    "2026": (20, 8, 5, 66),
}


def sync_students(
    education_code: str, year: int, qs_filters: dict, project_id: int, block_id: int, track_id: int
) -> dict:
    """Sync seniorstage students with Sparta.

    A student that cannot be synced is reported and skipped, so it does not stop the others. An invalid address
    is a warning: it comes from SPARTA, and the education office has to correct it there.

    :param education_code: The education code of the students to sync.
    :param year: The year of the students to sync.
    :param qs_filters: Filters to apply to the students queryset.
    :param project_id: The project to sync the students to.
    :param block_id: The block to sync the students to.
    :param track_id: The track to sync the students to.
    :returns: A dictionary mapping the SPARTA student IDs to the Metis student IDs.
    """
    student_map = {}
    metis_bot = User.objects.get(username="metis")
    qs = Lacedeamon(education_code, year).get_students().filter(**qs_filters)

    for student in qs:
        try:
            with transaction.atomic():
                student_map[student.id] = sync_sparta_student(student, project_id, block_id, track_id, metis_bot)
        except InvalidEmailError as exc:
            logger.warning("Skipping SPARTA student %s: %s", student.id, exc)
        except Exception:
            logger.exception("Failed to sync SPARTA student %s", student.id)

    return student_map


def find_sparta_student_user(email: str, username: str) -> User | None:
    """Find the user of a SPARTA student.

    That is the user with the email address and the username of the student, as the sync has always used. If there
    is none, it is the only user that has the email address, in `User.email` or in allauth.

    :param email: The validated email address of the student.
    :param username: The username a new user of the student would get.
    :returns: The user, or None if nobody has the email address.
    :raises ValueError: If several users have the email address and none of them has the username.
    """
    user = User.objects.filter(email__iexact=email, username=username).first()

    if user:
        return user

    user_ids = set(User.objects.filter(email__iexact=email).values_list("pk", flat=True))
    user_ids.update(EmailAddress.objects.filter(email__iexact=email).values_list("user_id", flat=True))

    if len(user_ids) > 1:
        raise ValueError(f"Cannot choose a user for {email!r}: several users have that email address")

    return User.objects.get(pk=user_ids.pop()) if user_ids else None


def sync_sparta_student(student: SpartaStudent, project_id: int, block_id: int, track_id: int, metis_bot: User) -> int:
    """Sync a SPARTA student: their user, their email address and their student in the project.

    The user is the one that has the email address (see `find_sparta_student_user`). Nobody is guessed: when several
    users have it and none of them has the username too, or when the username of a new user belongs to a user with
    another email address, the student is not synced until that is sorted out.

    :param student: The SPARTA student.
    :param project_id: The project of the student.
    :param block_id: The block of the student.
    :param track_id: The track of the student.
    :param metis_bot: The user to credit for a student that is created.
    :returns: The ID of the Metis student.
    :raises InvalidEmailError: If the email address is invalid.
    :raises ValueError: If several users have it and none of them has the username, or if the username of a new
        user belongs to a user with another email address.
    """
    email = validate_email_address(student.email or "")
    username = email.split("@")[0]
    user = find_sparta_student_user(email, username)

    if user is None:
        if User.objects.filter(username=username).exists():
            raise ValueError(f"Cannot create a user for {email!r}: {username!r} belongs to a user with another email")

        user = User.objects.create(
            username=username,
            email=email,
            password=f"!{get_random_string(40)}",  # not a usable password, they will use UGent OAuth
            first_name=student.first_name,
            last_name=student.last_name,
        )

    if not EmailAddress.objects.filter(email__iexact=email).exists():
        EmailAddress.objects.create(
            user=user, email=email, verified=True, primary=not user.emailaddress_set.filter(primary=True).exists()
        )

    s, _ = Student.objects.get_or_create(
        user=user,
        project_id=project_id,
        block_id=block_id,
        track_id=track_id,
        defaults={
            "created_by": metis_bot,
            "updated_by": metis_bot,
            "number": student.number or "00000000",
        },
    )

    if student.number and (s.number == "00000000" and s.number != student.number):
        s.number = student.number
        s.save()

    return s.pk


@db_periodic_task(crontab(hour="*/2", minute="10"))
def sync_huisartsen_internships_with_sparta() -> None:
    """Sync huisartsen internships with Sparta."""
    education_code = "geneeskunde"

    for year in [2025, 2026]:
        project_id, block_id, track_id, period_id = SPARTA_PROJECTS[str(year)]

        metis_bot = User.objects.get(username="metis")
        student_map = sync_students(
            education_code,
            year,
            {"internships__discipline__code": "SPEC_HUISARTS"},
            project_id,
            block_id,
            track_id,
        )

        qs = Lacedeamon(education_code, year).get_internships().filter(is_active=True, discipline__code="SPEC_HUISARTS")

        for internship in qs:
            if internship.student_id not in student_map:  # type: ignore
                print(f"Student {internship.student_id} not found...")  # type: ignore
                continue

            if not internship.start_date or not internship.end_date:
                print(f"Internship {internship.id} has no start or end date...")
                continue

            try:
                obj = Internship.objects.get(
                    project_id=project_id,
                    period_id=period_id,
                    student_id=student_map[internship.student_id],  # type: ignore
                    status__in=[Internship.PREPLANNING, Internship.CONCEPT, Internship.DEFINITIVE],
                )

                if obj.start_date.day != internship.start_date.day or obj.end_date.day != internship.end_date.day:
                    print(
                        f"Updating internship {obj} from {obj.start_date.day} to {internship.start_date.day}"
                        f" and from {obj.end_date.day} to {internship.end_date.day}"
                    )
                    obj.start_date = internship.start_date
                    obj.end_date = internship.end_date
                    obj.save()

            except Internship.MultipleObjectsReturned:
                print(f"Multiple internships found for SPARTA id {internship}...")

            except Internship.DoesNotExist:
                print(f"Internship does not exist on Metis... SPARTA id {internship.id}; creating...")

                Internship.objects.get_or_create(
                    project_id=project_id,
                    track_id=track_id,
                    period_id=period_id,
                    student_id=student_map[internship.student_id],  # type: ignore
                    start_date=internship.start_date,
                    end_date=internship.end_date,
                    status=Internship.PREPLANNING,
                    discipline_id=5,
                    defaults={
                        "created_by": metis_bot,
                        "updated_by": metis_bot,
                        "is_approved": False,
                    },
                )


@db_periodic_task(crontab(hour="*/2", minute="0"))
def sync_huisartsen_students_with_sparta() -> None:
    """Sync huisartsen students with Sparta."""
    metis_bot = User.objects.get(username="metis")
    user_type = ContentType.objects.get_for_model(User)

    education_code = "geneeskunde"

    for year in [2025, 2026]:
        project_id, _, _, _ = SPARTA_PROJECTS[str(year)]
        deamon = Lacedeamon(education_code, year)

        for student in Student.objects.filter(project_id=project_id):
            sparta_student = deamon.get_student_by_number(student.number)

            if sparta_student:
                student.oasis_data = {
                    "uuid": sparta_student.oasis_uuid,
                    "image_filename": sparta_student.image_filename,
                }
                student.updated_by = metis_bot  # type: ignore
                student.save()

                country_code = "NL" if sparta_student.address_country == "2" else "BE"

                if sparta_student.address_street:
                    Address.objects.get_or_create(
                        object_id=student.user.id,
                        content_type=user_type,
                        address=sparta_student.address_street,
                        city=sparta_student.address_city,
                        postcode=sparta_student.address_postcode,
                        country=country_code,
                    )

                if sparta_student.mobile:
                    try:
                        number = PhoneNumber.format_phone_number(sparta_student.mobile, country_code)
                    except DjangoValidationError:
                        logger.warning(
                            "Skipping phone number of SPARTA student %s: %r", sparta_student.id, sparta_student.mobile
                        )
                    else:
                        PhoneNumber.objects.get_or_create(
                            object_id=student.user.id,
                            content_type=user_type,
                            type=PhoneNumber.MOBILE,
                            number=number,
                        )
