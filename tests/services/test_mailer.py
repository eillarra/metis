import pytest
from django.core.mail.backends.smtp import EmailBackend

from metis.models import EmailLog
from metis.services.mailer import (
    clean_shared_email,
    format_address,
    sanitize_address,
    schedule_email,
)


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


@pytest.mark.unit
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("admin@example.com", "admin@example.com"),
        ("Admin One <admin@example.com>", "Admin One <admin@example.com>"),
        ("info++asterix@comic.com", "info@comic.com"),
        ("laure.decreton@ugent.be>", None),
        ("not-an-email", None),
    ],
)
def test_sanitize_address(raw, expected):
    """Valid addresses (bare, display-name, shared aliases) are normalized; malformed ones are rejected."""
    assert sanitize_address(raw) == expected


@pytest.mark.unit
def test_schedule_email_drops_malformed_addresses(db):
    """Regression METIS-BACKEND-8K: a malformed address is dropped instead of poisoning the send queue."""
    schedule_email(
        to=["laure.decreton@ugent.be>", "admin@example.com"],
        subject="drop malformed",
        text_content="body",
    )

    log = EmailLog.objects.get(subject="drop malformed")

    assert log.to == ["admin@example.com"]


@pytest.mark.unit
def test_schedule_email_skips_log_when_no_valid_recipients(db):
    """When every recipient is invalid, no email log is queued."""
    schedule_email(
        to=["laure.decreton@ugent.be>"],
        subject="no valid recipients",
        text_content="body",
    )

    assert not EmailLog.objects.filter(subject="no valid recipients").exists()


@pytest.mark.unit
def test_format_address_quotes_display_name_with_period():
    """A display name containing a period must be quoted (RFC 5322 dot-atom rules)."""
    user = type("FakeUser", (), {"name": "Dr. Annick Vermeersch", "email": "annick@example.com"})()

    assert format_address(user) == '"Dr. Annick Vermeersch" <annick@example.com>'


@pytest.mark.unit
def test_format_address_with_period_survives_smtp_prep_address():
    """Regression for METIS-BACKEND-84: an unquoted period in the display name made
    Django's SMTP backend raise ``ValueError: ... period in 'phrase'`` in ``prep_address``.
    """
    user = type("FakeUser", (), {"name": "Dr. Annick Vermeersch", "email": "annick@example.com"})()

    # prep_address doesn't use `self`, so it can be called unbound without a live SMTP connection.
    EmailBackend.prep_address(None, format_address(user))
