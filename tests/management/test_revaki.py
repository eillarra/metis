"""Tests for the REVAKI sync command."""

import pytest

from metis.services.sparta.models import SpartaMonitor, SpartaStudent
from metis.utils.emails import InvalidEmailError
from tests._factories import AdminFactory


@pytest.fixture
def command(db):
    """Return the command with its logger, importing it once the bot user exists."""
    AdminFactory()

    from metis.management.commands.revaki import Command, RevakiSyncLogger

    command = Command()
    command.logger = RevakiSyncLogger()
    return command


@pytest.mark.parametrize("email", [None, "", "not-an-email"])
def test_get_or_create_supervisor_user_skips_a_monitor_without_a_usable_email(command, email):
    """A monitor with a missing or invalid email address is skipped, not an AttributeError."""
    monitor = SpartaMonitor(id=1, name="Doe Jane", email=email)

    assert command.get_or_create_supervisor_user(monitor) is None


@pytest.mark.parametrize("email", [None, "", "not-an-email"])
def test_create_metis_students_refuses_a_student_without_a_usable_email(command, email):
    """A student with a missing or invalid email address is reported, not an AttributeError."""
    student = SpartaStudent(id=1, email=email, first_name="Jane", last_name="Doe")

    with pytest.raises(InvalidEmailError, match="Invalid email address"):
        command.create_metis_students(student)


def test_logger_does_not_write_a_file_without_entries(command, tmp_path):
    """A run without errors or warnings leaves no log file behind."""
    command.logger.log_file_path = tmp_path / "revaki-errors.md"

    command.logger.save_to_file()

    assert not command.logger.log_file_path.exists()


def test_logger_groups_errors_and_warnings_by_year(command, tmp_path):
    """Errors and warnings are written per year, with entries without a year last."""
    logger = command.logger
    logger.log_file_path = tmp_path / "revaki-errors.md"

    logger.set_year(2025)
    logger.error("boom")
    logger.set_year(None)
    logger.warning("careful")

    logger.save_to_file()

    content = logger.log_file_path.read_text()
    assert "2025\n====\n" in content
    assert "Errors:\n  - boom\n" in content
    assert "General\n=======\n" in content
    assert "Warnings:\n  - careful\n" in content
    assert content.index("2025") < content.index("General")
