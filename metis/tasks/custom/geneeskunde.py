from allauth.account.models import EmailAddress
from django.contrib.contenttypes.models import ContentType
from django.utils.crypto import get_random_string
from huey import crontab
from huey.contrib.djhuey import db_periodic_task
from phonenumbers import PhoneNumberFormat, format_number, parse

from metis.models import Internship, Student, User
from metis.models.rel import Address, PhoneNumber
from metis.services.sparta import Lacedeamon


SPARTA_PROJECTS = {
    "2024": (8, 8, 5, 33),
    "2025": (14, 8, 5, 49),
    "2026": (20, 8, 5, 66),
}


def sync_students(
    education_code: str, year: int, qs_filters: dict, project_id: int, block_id: int, track_id: int
) -> dict:
    """Sync seniorstage students with Sparta.

    :param education_code: The education code of the students to sync.
    :param year: The year of the students to sync.
    :param qs_filters: Filters to apply to the students queryset.
    :returns: A dictionary mapping the SPARTA student IDs to the Metis student IDs.
    """
    student_map = {}
    metis_bot = User.objects.get(username="metis")
    qs = Lacedeamon(education_code, year).get_students().filter(**qs_filters)

    for student in qs:
        email = student.email.lower().strip()
        user, _ = User.objects.get_or_create(
            email=student.email.lower().strip(),
            username=email.split("@")[0],
            defaults={
                "password": f"!{get_random_string(40)}",  # not a usable password, they will use UGent OAuth
                "first_name": student.first_name,
                "last_name": student.last_name,
            },
        )

        EmailAddress.objects.get_or_create(
            user=user,
            email=email,
            defaults={
                "verified": True,
                "primary": True,
            },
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

        student_map[student.id] = s.pk

    return student_map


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

                country_code = None

                if sparta_student.address_street:
                    country_code = "NL" if sparta_student.address_country == "2" else "BE"
                    Address.objects.get_or_create(
                        object_id=student.user.id,
                        content_type=user_type,
                        address=sparta_student.address_street,
                        city=sparta_student.address_city,
                        postcode=sparta_student.address_postcode,
                        country=country_code,
                    )

                if sparta_student.mobile:
                    n = parse(sparta_student.mobile, country_code)
                    number = format_number(n, PhoneNumberFormat.INTERNATIONAL)

                    PhoneNumber.objects.get_or_create(
                        object_id=student.user.id,
                        content_type=user_type,
                        type=PhoneNumber.MOBILE,
                        number=number,
                    )
