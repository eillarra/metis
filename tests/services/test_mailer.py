import pytest

from metis.models import EmailLog
from metis.services.mailer import clean_shared_email, schedule_email


@pytest.mark.parametrize(
    "fake_email,email",
    [
        ("info++asterix@comic.com", "info@comic.com"),
        ("info++obelix@comic.com", "info@comic.com"),
        ("info++panoramix@comic.com", "info@comic.com"),
    ],
)
def test_clean_shared_email(fake_email, email):
    """Test that shared email is cleaned."""
    assert clean_shared_email(fake_email) == email


@pytest.mark.unit
def test_schedule_email_dedupes_cc_against_to(db):
    """Addresses present in ``to`` are dropped from ``cc``."""
    schedule_email(
        to=["admin@example.com"],
        cc=["admin@example.com", "mentor@example.com"],
        subject="dedupe cc vs to",
        text_content="body",
    )

    log = EmailLog.objects.get(subject="dedupe cc vs to")

    assert "admin@example.com" in log.to
    assert "mentor@example.com" in log.cc
    assert "admin@example.com" not in log.cc


@pytest.mark.unit
def test_schedule_email_dedupes_bare_address_across_to_and_cc(db):
    """A display-name ``to`` address collapses with the bare address in ``cc``."""
    schedule_email(
        to=["Admin One <admin@example.com>"],
        cc=["admin@example.com"],
        subject="dedupe display name",
        text_content="body",
    )

    log = EmailLog.objects.get(subject="dedupe display name")

    assert log.cc == []
    assert "<admin@example.com>" in log.to[0]


@pytest.mark.unit
def test_schedule_email_dedupes_within_cc(db):
    """Duplicate entries within ``cc`` are collapsed to one."""
    schedule_email(
        to=["admin@example.com"],
        cc=["mentor@example.com", "mentor@example.com"],
        subject="dedupe within cc",
        text_content="body",
    )

    log = EmailLog.objects.get(subject="dedupe within cc")

    assert log.cc == ["mentor@example.com"]
