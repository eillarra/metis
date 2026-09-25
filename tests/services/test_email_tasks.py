import datetime
from unittest import mock

import pytest

from metis.models.emails import EmailLog
from metis.tasks.emails import extract_and_reregister_users, send_email
from tests._factories import UserFactory


@mock.patch("metis.tasks.emails.reregister_inactive_users")
def test_extract_and_reregister_users(mock_reregister, db):
    """Test that extract_and_reregister_users correctly extracts user IDs and calls reregister function."""
    # Create users
    user1 = UserFactory()
    user2 = UserFactory()

    # Create email logs with user.id tags
    email1 = EmailLog.objects.create(
        from_email="test@ugent.be",
        to=["recipient1@test.be"],
        subject="Test 1",
        body="Body 1",
        tags=["_type:test", f"user.id:{user1.pk}"],
    )

    email2 = EmailLog.objects.create(
        from_email="test@ugent.be",
        to=["recipient2@test.be"],
        subject="Test 2",
        body="Body 2",
        tags=[f"user.id:{user2.pk}", "_type:test"],
    )

    # Email without user tag
    email3 = EmailLog.objects.create(
        from_email="test@ugent.be",
        to=["recipient3@test.be"],
        subject="Test 3",
        body="Body 3",
        tags=["_type:test"],
    )

    # Email with invalid user tag
    email4 = EmailLog.objects.create(
        from_email="test@ugent.be",
        to=["recipient4@test.be"],
        subject="Test 4",
        body="Body 4",
        tags=["user.id:invalid", "_type:test"],
    )

    emails = EmailLog.objects.filter(pk__in=[email1.pk, email2.pk, email3.pk, email4.pk])

    # Call function
    extract_and_reregister_users(emails)

    # Should only extract valid user IDs (user1 and user2)
    mock_reregister.assert_called_once()
    called_user_ids = mock_reregister.call_args[0][0]
    assert set(called_user_ids) == {user1.pk, user2.pk}


@mock.patch("metis.tasks.emails.reregister_inactive_users")
def test_extract_and_reregister_users_no_users(mock_reregister, db):
    """Test that extract_and_reregister_users handles emails without user tags."""
    # Create email logs without user tags
    email1 = EmailLog.objects.create(
        from_email="test@ugent.be",
        to=["recipient1@test.be"],
        subject="Test 1",
        body="Body 1",
        tags=["_type:test"],
    )

    emails = EmailLog.objects.filter(pk=email1.pk)

    # Call function
    extract_and_reregister_users(emails)

    # Should not call reregister function when no user IDs found
    mock_reregister.assert_not_called()


@mock.patch("metis.tasks.emails.reregister_inactive_users")
def test_extract_and_reregister_users_empty_queryset(mock_reregister, db):
    """Test that extract_and_reregister_users handles empty queryset."""
    emails = EmailLog.objects.none()

    # Call function
    extract_and_reregister_users(emails)

    # Should not call reregister function with empty list
    mock_reregister.assert_not_called()


@pytest.mark.unit
@mock.patch("metis.tasks.emails.sleep")
@mock.patch("metis.tasks.emails.reregister_inactive_users")
def test_send_email_sends_valid_email(mock_reregister, mock_sleep, db, mailoutbox):
    """A scheduled email with valid addresses is sent and marked as sent."""
    log = EmailLog.objects.create(
        from_email="test@ugent.be",
        to=["recipient@example.com"],
        subject="valid email",
        body="Body",
    )

    send_email()

    assert len(mailoutbox) == 1
    log.refresh_from_db()
    assert log.sent_at is not None


@pytest.mark.unit
@mock.patch("metis.tasks.emails.reregister_inactive_users")
def test_send_email_marks_log_failed_on_invalid_address(mock_reregister, db):
    """Regression METIS-BACKEND-8K: an invalid address is a terminal failure, not an endless retry."""
    log = EmailLog.objects.create(
        from_email="test@ugent.be",
        to=["laure.decreton@ugent.be>"],
        subject="poison",
        body="Body",
    )

    with mock.patch("metis.tasks.emails.EmailMultiAlternatives") as mock_msg:
        mock_msg.return_value.send.side_effect = ValueError("invalid address in address-list")

        send_email()

    log.refresh_from_db()
    assert log.sent_at == datetime.datetime.fromtimestamp(0, datetime.UTC)
