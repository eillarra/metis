from unittest import mock

from metis.models.emails import EmailLog
from metis.tasks.emails import extract_and_reregister_users
from metis.utils.factories import UserFactory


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
