"""Tests for the sync of the geneeskunde students with SPARTA."""

import logging
from collections.abc import Callable, Iterator
from unittest.mock import patch

import pytest
from allauth.account.models import EmailAddress
from django.db import IntegrityError

from metis.models import Project, Student, User
from metis.models.stages.programs import ProgramBlock, Track
from metis.services.sparta.models import SpartaStudent
from metis.tasks.custom.geneeskunde import (
    sync_huisartsen_internships_with_sparta,
    sync_huisartsen_students_with_sparta,
    sync_students,
)
from tests._factories import (
    AdminFactory,
    ProgramBlockFactory,
    ProjectFactory,
    StudentFactory,
    TrackFactory,
    UserFactory,
)


EMAIL = "jane.doe@example.com"
LOGGER_NAME = "metis.tasks.custom.geneeskunde"


@pytest.fixture(autouse=True)
def metis_bot(db) -> User:
    """Return the bot user the sync works as."""
    return AdminFactory()


@pytest.fixture
def project() -> Project:
    """Return the project the students are synced to."""
    return ProjectFactory()


@pytest.fixture
def block(project: Project) -> ProgramBlock:
    """Return the block the students are synced to."""
    return ProgramBlockFactory(program=project.program)


@pytest.fixture
def track(project: Project) -> Track:
    """Return the track the students are synced to."""
    return TrackFactory(program=project.program)


@pytest.fixture
def logs(caplog: pytest.LogCaptureFixture) -> Iterator[pytest.LogCaptureFixture]:
    """Capture what the sync reports: the test settings switch logging off."""
    logging.disable(logging.NOTSET)
    try:
        with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
            yield caplog
    finally:
        logging.disable()


@pytest.fixture
def sync(project: Project, block: ProgramBlock, track: Track, logs: pytest.LogCaptureFixture) -> Callable[..., dict]:
    """Return a function that syncs SPARTA students to the project and returns the student map.

    The sync reports the students it skips and carries on, so the function checks that only happens when expected.
    """

    def run(*sparta_students: SpartaStudent, skipped: int = 0) -> dict:
        def reports() -> list[logging.LogRecord]:
            return [record for record in logs.records if record.name == LOGGER_NAME]

        reports_before = len(reports())

        with patch("metis.tasks.custom.geneeskunde.Lacedeamon") as lacedeamon:
            lacedeamon.return_value.get_students.return_value.filter.return_value = sparta_students
            student_map = sync_students("geneeskunde", 2026, {}, project.pk, block.pk, track.pk)

        assert len(reports()) - reports_before == skipped
        return student_map

    return run


def sparta_student(
    sparta_id: int = 1, email: str | None = "john.smith@example.com", **fields: str | None
) -> SpartaStudent:
    """Return a SPARTA student, as the sync reads it."""
    defaults = {"first_name": "John Henry", "last_name": "Smith", "number": "01234567"}
    return SpartaStudent(id=sparta_id, email=email, **(defaults | fields))


def test_sync_students_creates_user_and_student(sync, project, metis_bot):
    """A new SPARTA student gets a user, a verified email address and a student in the project, made by the bot."""
    student_map = sync(sparta_student(email=" John.Smith@Example.com "))

    user = User.objects.get(email="john.smith@example.com")
    assert (user.username, user.first_name, user.last_name) == ("john.smith", "John Henry", "Smith")
    assert not user.has_usable_password()
    assert EmailAddress.objects.filter(user=user, email="john.smith@example.com", verified=True, primary=True).exists()
    student = Student.objects.get(user=user, project=project)
    assert student.number == "01234567"
    assert (student.created_by, student.updated_by) == (metis_bot, metis_bot)
    assert student_map == {1: student.pk}


def test_sync_students_is_idempotent(sync):
    """Syncing the same students again changes nothing."""
    first_map = sync(sparta_student())
    users, students, emails = User.objects.count(), Student.objects.count(), EmailAddress.objects.count()

    assert sync(sparta_student()) == first_map
    assert (User.objects.count(), Student.objects.count(), EmailAddress.objects.count()) == (users, students, emails)


def test_sync_students_fills_in_student_number(sync):
    """A student number that SPARTA only knows later replaces the placeholder."""
    [student_pk] = sync(sparta_student(number=None)).values()
    assert Student.objects.get(pk=student_pk).number == "00000000"

    sync(sparta_student(number="01234567"))
    assert Student.objects.get(pk=student_pk).number == "01234567"


@pytest.mark.parametrize("stored_email", ["jane.doe@example.com", "Jane.Doe@Example.com"])
def test_sync_students_matches_user_by_email_address(sync, project, stored_email):
    """A user that has the email address is the student, whatever its username is."""
    user = UserFactory(username="jdoe", email=stored_email)
    users = User.objects.count()

    student_map = sync(sparta_student(1, "jane.doe@example.com"))

    assert User.objects.count() == users
    assert user.emailaddress_set.count() == 1
    assert Student.objects.get(project=project, user=user).pk == student_map[1]


def two_users_with_email(email: str, username: str, other_username: str) -> tuple[User, User]:
    """Return two users that have the same email address, as there were in production.

    Only the second one has the address verified: allauth wants a verified address to be unique.
    """
    user = UserFactory(username=username, email=email)
    EmailAddress.objects.filter(user=user).update(verified=False)
    other = UserFactory(username=other_username, email=email)
    return user, other


def test_sync_students_keeps_the_user_it_synced_before(sync, project, block, track):
    """Users that share an email address do not change who the student is.

    The user with the email address and the username is the one the sync has always used, so it is the one with the
    student, whichever of the two has the address verified. The old code did this too: the test guards that the fix for
    METIS-BACKEND-8R does not move students that were synced before.
    """
    user, _ = two_users_with_email(EMAIL, "jane.doe", "jdoe")
    student = StudentFactory(user=user, project=project, block=block, track=track)

    assert sync(sparta_student(1, EMAIL)) == {1: student.pk}
    assert Student.objects.filter(project=project).count() == 1


def test_sync_students_skips_email_address_of_several_users(sync, logs):
    """Regression test for METIS-BACKEND-8R: with a choice between users that share the address, none is taken."""
    two_users_with_email(EMAIL, "j.doe", "jdoe")

    assert sync(sparta_student(1, EMAIL), skipped=1) == {}
    assert not Student.objects.filter(user__email=EMAIL).exists()
    [report] = logs.records
    assert report.levelno == logging.ERROR
    assert report.getMessage() == "Failed to sync SPARTA student 1"


def test_sync_students_skips_email_address_of_user_made_by_hand_and_other_user(sync):
    """The users that have the address are also counted by `User.email`, not only by what allauth knows."""
    by_hand = UserFactory(username="jdoe", email=EMAIL)
    EmailAddress.objects.filter(user=by_hand).delete()
    UserFactory(username="j.doe", email=EMAIL)

    assert sync(sparta_student(1, EMAIL), skipped=1) == {}


def test_sync_students_skips_email_address_in_user_email_of_one_and_in_allauth_of_another(sync):
    """A user that has the address in `User.email` and another that has it in allauth only are two holders."""
    by_hand = UserFactory(username="j.doe", email=EMAIL)
    EmailAddress.objects.filter(user=by_hand).delete()
    in_allauth = UserFactory(username="jdoe", email="jane@home.example.com")
    EmailAddress.objects.filter(user=in_allauth).update(email=EMAIL)  # not in its `User.email`

    assert sync(sparta_student(1, EMAIL), skipped=1) == {}


def test_sync_students_matches_only_user_with_email_in_allauth(sync, project):
    """The only user that has the email address in allauth is the student, also if `User.email` is another address."""
    user = UserFactory(username="jdoe", email="jane@home.example.com")
    EmailAddress.objects.filter(user=user).update(email=EMAIL)  # not in its `User.email`
    users = User.objects.count()

    student_map = sync(sparta_student(1, EMAIL))

    assert User.objects.count() == users
    assert Student.objects.get(project=project, user=user).pk == student_map[1]
    assert EmailAddress.objects.filter(email=EMAIL).count() == 1


def test_sync_students_matches_only_user_with_email_made_by_hand(sync, project):
    """The only user with the email address is the student, also if allauth does not know it and the username differs.

    Making a second user for them was how users with the same address came to be.
    """
    user = UserFactory(username="jdoe", email=EMAIL)
    EmailAddress.objects.filter(user=user).delete()
    users = User.objects.count()

    student_map = sync(sparta_student(1, EMAIL))

    assert User.objects.count() == users
    assert Student.objects.get(project=project, user=user).pk == student_map[1]
    assert EmailAddress.objects.filter(user=user, email=EMAIL, verified=True, primary=True).exists()


def test_sync_students_matches_only_user_with_unverified_email_address(sync, project):
    """The only user with the email address is the student, also if the address is not verified."""
    user = UserFactory(username="jdoe", email=EMAIL)
    EmailAddress.objects.filter(user=user).update(verified=False)

    student_map = sync(sparta_student(1, EMAIL))

    assert Student.objects.get(project=project, user=user).pk == student_map[1]
    assert not user.emailaddress_set.get().verified


def test_sync_students_does_not_register_an_email_address_twice(sync, project):
    """An address that allauth has for another user is not registered for the user of the student as well."""
    user = UserFactory(username="jane.doe", email=EMAIL)
    EmailAddress.objects.filter(user=user).delete()
    UserFactory(username="jdoe", email=EMAIL)

    student_map = sync(sparta_student(1, EMAIL))

    assert Student.objects.get(project=project, user=user).pk == student_map[1]
    assert EmailAddress.objects.filter(email=EMAIL).count() == 1


@pytest.mark.parametrize("other_email", ["jane.doe@students.example.com", "jane.doe@example.com>"])
def test_sync_students_username_taken_by_other_email(sync, logs, other_email):
    """Regression test for METIS-BACKEND-8R: a taken username is reported, and does not stop the sync.

    The user with that username has another email address. That can be the same person, whose address changed,
    or someone else: either way the student is neither linked to that user, nor given a second user, until
    someone sorts it out.
    """
    other = UserFactory(username="jane.doe", email=other_email)
    users = User.objects.count()

    student_map = sync(
        sparta_student(1, "jane.doe@example.com", first_name="Jane", last_name="Doe"),
        sparta_student(2, "john.smith@example.com"),
        skipped=1,
    )

    assert list(student_map) == [2]
    assert User.objects.count() == users + 1
    assert not User.objects.filter(email="jane.doe@example.com").exists()
    assert not Student.objects.filter(user=other).exists()
    [report] = logs.records
    assert report.levelno == logging.ERROR
    assert report.getMessage() == "Failed to sync SPARTA student 1"
    assert "'jane.doe' belongs to a user with another email" in str(report.exc_info[1])


def test_sync_students_username_taken_by_other_email_is_sorted_out(sync, project):
    """Once the other user has the email address that SPARTA has, the student is matched with that user."""
    other = UserFactory(username="jane.doe", email="jane.doe@students.example.com")
    jane = sparta_student(1, "jane.doe@example.com")
    assert sync(jane, skipped=1) == {}

    User.objects.filter(pk=other.pk).update(email="jane.doe@example.com")
    EmailAddress.objects.filter(user=other).update(email="jane.doe@example.com")

    student_map = sync(jane)
    assert Student.objects.get(project=project, user=other).pk == student_map[1]


def test_sync_students_matches_user_made_by_hand(sync, project):
    """A user with the email and the username, but without an email address record, is the student."""
    user = UserFactory(username="jane.doe", email="jane.doe@example.com")
    EmailAddress.objects.filter(user=user).delete()
    users = User.objects.count()

    student_map = sync(sparta_student(1, "jane.doe@example.com"))

    assert User.objects.count() == users
    assert Student.objects.get(project=project, user=user).pk == student_map[1]
    assert EmailAddress.objects.filter(user=user, email="jane.doe@example.com", primary=True).exists()


def test_sync_students_keeps_primary_email_address_of_matched_user(sync):
    """A matched user that has another primary email address keeps it, the SPARTA address is added as secondary."""
    user = UserFactory(username="jane.doe", email="jane.doe@example.com")
    EmailAddress.objects.filter(user=user).update(
        email="jane@home.example.com"
    )  # its only record is another address now

    sync(sparta_student(1, "jane.doe@example.com"))

    assert user.emailaddress_set.get(primary=True).email == "jane@home.example.com"
    assert user.emailaddress_set.filter(email="jane.doe@example.com", primary=False).exists()


def test_sync_students_same_username_in_one_run(sync):
    """Two students with the same part before the `@` are not the same person: the second one is skipped."""
    student_map = sync(sparta_student(1, "john@example.com"), sparta_student(2, "john@example.org"), skipped=1)

    assert list(student_map) == [1]
    assert User.objects.filter(username="john").count() == 1


@pytest.mark.parametrize("email", ["jane.doe@example.com>", "not-an-email", "", None])
def test_sync_students_skips_invalid_email(sync, logs, email):
    """A student with an invalid email address is skipped without an error: SPARTA has to fix the address.

    The sync must not open a Sentry issue on every run for data it does not own, so it reports a warning.
    """
    users = User.objects.count()

    student_map = sync(sparta_student(1, email), sparta_student(2, "john.smith@example.com"), skipped=1)

    assert list(student_map) == [2]
    assert User.objects.count() == users + 1
    [report] = logs.records
    assert report.levelno == logging.WARNING
    assert report.getMessage() == f"Skipping SPARTA student 1: Invalid email address: {email or ''!r}"


def test_sync_students_rolls_back_a_student_that_fails(sync):
    """Whatever fails for a student leaves nothing behind, and does not stop the others."""
    users = User.objects.count()
    get_or_create_student = Student.objects.get_or_create

    def fail_for_first(*args: object, user: User, **kwargs: object) -> tuple[Student, bool]:
        if user.email == "first@example.com":
            raise IntegrityError("duplicate")
        return get_or_create_student(*args, user=user, **kwargs)

    with patch.object(Student.objects, "get_or_create", side_effect=fail_for_first):
        student_map = sync(sparta_student(1, "first@example.com"), sparta_student(2, "second@example.com"), skipped=1)

    assert list(student_map) == [2]
    assert not User.objects.filter(email="first@example.com").exists()  # no user left behind
    assert not EmailAddress.objects.filter(email="first@example.com").exists()
    assert User.objects.count() == users + 1


def test_sync_students_reports_student_of_another_track(sync, project, block):
    """A user that is a student of the project and block already, in another track, is reported and skipped."""
    user = UserFactory(username="john.smith", email="john.smith@example.com")
    StudentFactory(user=user, project=project, block=block, track=TrackFactory(program=project.program))

    assert sync(sparta_student(1, "john.smith@example.com"), skipped=1) == {}


def test_sync_task_survives_a_student_that_cannot_be_synced(project, block, track, logs):
    """Regression test for METIS-BACKEND-8R: the task that syncs the internships keeps going."""
    UserFactory(username="jane.doe", email="jane.doe@students.example.com")
    sparta_projects = {year: (project.pk, block.pk, track.pk, 0) for year in ("2025", "2026")}

    with (
        patch.dict("metis.tasks.custom.geneeskunde.SPARTA_PROJECTS", sparta_projects, clear=True),
        patch("metis.tasks.custom.geneeskunde.Lacedeamon") as lacedeamon,
    ):
        lacedeamon.return_value.get_students.return_value.filter.return_value = [
            sparta_student(1, "jane.doe@example.com"),
            sparta_student(2, "john.smith@example.com"),
        ]
        lacedeamon.return_value.get_internships.return_value.filter.return_value = []
        sync_huisartsen_internships_with_sparta.call_local()

    assert Student.objects.filter(project=project, user__email="john.smith@example.com").exists()
    assert not Student.objects.filter(user__email="jane.doe@example.com").exists()
    assert len(logs.records) == 2  # Jane, for 2025 and for 2026


@pytest.mark.parametrize(
    ("mobile", "address_country", "expected"),
    [
        ("not-a-phone-number", "", None),
        ("0470 12 34 56", "", "+32 470 12 34 56"),
        ("06 12345678", "2", "+31 6 12345678"),
    ],
)
def test_sync_huisartsen_students_task_syncs_the_mobile_when_possible(
    project, block, track, logs, mobile, address_country, expected
):
    """A mobile that cannot be parsed is skipped, and a national number is parsed with the student's country.

    Regression test: parsing a national number with no country code raised and stopped the task.
    """
    student = StudentFactory(project=project, block=block, track=track, number="01234567")
    sparta_projects = {year: (project.pk, block.pk, track.pk, 0) for year in ("2025", "2026")}
    sparta = SpartaStudent(id=1, mobile=mobile, address_country=address_country, number="01234567")

    with (
        patch.dict("metis.tasks.custom.geneeskunde.SPARTA_PROJECTS", sparta_projects, clear=True),
        patch("metis.tasks.custom.geneeskunde.Lacedeamon") as lacedeamon,
    ):
        lacedeamon.return_value.get_student_by_number.return_value = sparta
        sync_huisartsen_students_with_sparta.call_local()

    numbers = list(student.user.phone_numbers.values_list("number", flat=True))
    assert numbers == ([expected] if expected else [])

    if expected is None:
        assert [report.levelno for report in logs.records] == [logging.WARNING, logging.WARNING]
        assert "Skipping phone number of SPARTA student 1" in logs.records[0].getMessage()
    else:
        assert logs.records == []
