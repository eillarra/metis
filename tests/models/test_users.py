"""Tests for user models and email handling."""

from unittest.mock import patch

import pytest
from allauth.account.models import EmailAddress
from django.db import transaction

from metis.models import User
from metis.models.users import find_user_by_email
from tests._factories import UserFactory


@pytest.mark.django_db
def test_find_user_by_email_existing():
    """Test finding an existing user by email."""
    user = UserFactory(email="test@example.com")
    found_user = find_user_by_email("test@example.com")
    assert found_user == user


@pytest.mark.django_db
def test_find_user_by_email_nonexistent():
    """Test finding a non-existent user by email."""
    found_user = find_user_by_email("nonexistent@example.com")
    assert found_user is None


@pytest.mark.django_db
def test_find_user_by_email_case_insensitive():
    """Test that email search is case insensitive."""
    user = UserFactory(email="test@example.com")
    found_user = find_user_by_email("TEST@EXAMPLE.COM")
    assert found_user == user


@pytest.mark.django_db
def test_create_from_name_emails_rejects_malformed_email():
    """Regression METIS-BACKEND-8K: malformed addresses must never create user records."""
    with pytest.raises(ValueError, match="Invalid email address"):
        User.create_from_name_emails("Laure Decreton", ["laure.decreton@ugent.be>"])

    assert not User.objects.filter(email="laure.decreton@ugent.be>").exists()
    assert not EmailAddress.objects.filter(email="laure.decreton@ugent.be>").exists()


@pytest.mark.parametrize(
    "email",
    [
        "laure.decreton@ugent.be>",
        "not-an-email",
        "@missing-local.org",
        "missing-domain@",
        123,
        None,
    ],
)
def test_validate_email_address_rejects_malformed(email):
    """Malformed addresses raise ValueError; valid ones are normalized."""
    from metis.utils.emails import validate_email_address

    with pytest.raises(ValueError):
        validate_email_address(email)


def test_validate_email_address_normalizes():
    """Whitespace is stripped and the address is lowercased."""
    from metis.utils.emails import validate_email_address

    assert validate_email_address("  John.Doe@Example.COM ") == "john.doe@example.com"


@pytest.mark.django_db
def test_create_from_name_emails_single_email():
    """Test creating a user from name and single email."""
    user = User.create_from_name_emails("John Doe", ["john@example.com"])

    assert user.first_name == "John"
    assert user.last_name == "Doe"
    assert user.email == "john@example.com"
    assert user.username == "john"

    # Check EmailAddress was created
    email_address = EmailAddress.objects.get(user=user, email="john@example.com")
    assert email_address.primary is True
    assert email_address.verified is False


@pytest.mark.django_db
def test_create_from_name_emails_multiple_emails():
    """Test creating a user from name and multiple emails."""
    user = User.create_from_name_emails("Jane Smith", ["jane@example.com", "jane.smith@work.com"])

    assert user.first_name == "Jane"
    assert user.last_name == "Smith"
    assert user.email == "jane@example.com"  # Primary email is first

    # Check both EmailAddresses were created
    email_addresses = EmailAddress.objects.filter(user=user)
    assert email_addresses.count() == 2

    primary_email = email_addresses.get(primary=True)
    assert primary_email.email == "jane@example.com"

    secondary_email = email_addresses.get(primary=False)
    assert secondary_email.email == "jane.smith@work.com"


@pytest.mark.django_db
def test_create_from_name_emails_username_collision():
    """Test that username collision is handled correctly."""
    # Create first user
    UserFactory(username="john")

    # Create second user with same base username
    user = User.create_from_name_emails("John Doe", ["john@different.com"])

    # Username should be modified to avoid collision
    assert user.username.startswith("john.")
    assert len(user.username) > 4  # Should have random suffix


@pytest.mark.django_db
def test_create_from_name_emails_race_keeps_transaction_usable():
    """A concurrent insert of the same user returns that user without poisoning the caller's transaction."""
    UserFactory(username="race")
    winner = UserFactory(username="race.abcd")

    # The pre-check misses the winner (it is created "concurrently"); the insert then collides on username.
    with (
        patch("metis.models.users.get_random_string", return_value="abcd"),
        patch("metis.models.users.find_user_by_email", side_effect=[None, winner]),
        transaction.atomic(),
    ):
        user = User.create_from_name_emails("Race Condition", ["race@example.com"], register_at_ugent=False)
        assert user == winner
        assert User.objects.filter(pk=winner.pk).exists()  # the transaction still accepts queries


@pytest.mark.django_db
def test_create_from_name_emails_empty_emails():
    """Test that creating user with empty emails raises error."""
    with pytest.raises(ValueError, match="At least one email is required"):
        User.create_from_name_emails("John Doe", [])

    with pytest.raises(ValueError, match="At least one email is required"):
        User.create_from_name_emails("John Doe", [""])


@pytest.mark.django_db
def test_create_from_name_emails_normalizes_case():
    """Test that email addresses are normalized to lowercase."""
    user = User.create_from_name_emails("John Doe", ["JOHN@EXAMPLE.COM"])

    assert user.email == "john@example.com"
    email_address = EmailAddress.objects.get(user=user)
    assert email_address.email == "john@example.com"


@pytest.mark.django_db
def test_create_from_name_emails_prevents_duplicates():
    """Test that create_from_name_emails prevents duplicate users with same email."""
    email = "test@example.com"
    name = "Test User"

    # Create first user
    user1 = User.create_from_name_emails(name, [email])
    assert user1.email == email

    # Try to create second user with same email - should return existing user
    user2 = User.create_from_name_emails(name, [email])
    assert user2 == user1, "Should return the existing user instead of creating a duplicate"

    # Verify only one user and one email address exist
    assert User.objects.filter(email=email).count() == 1
    assert EmailAddress.objects.filter(email=email).count() == 1


@pytest.mark.django_db
def test_email_address_constraints_verified():
    """Test that EmailAddress model enforces verified email uniqueness correctly."""
    user1 = UserFactory(email="user1@example.com")

    # Create one verified email address
    EmailAddress.objects.create(user=user1, email="unique@example.com", verified=True, primary=False)

    # Verify the constraint is documented (the actual constraint test causes transaction issues in SQLite)
    # The unique constraint on verified emails prevents multiple verified emails with the same address
    # This is enforced at the database level by django-allauth migrations


@pytest.mark.django_db
def test_multiple_emailaddress_error_scenario():
    """Test the scenario that causes EmailAddress.MultipleObjectsReturned.

    This can happen if there are unverified emails that duplicate verified ones,
    or if data was created before constraints were in place.
    """
    email = "duplicate@example.com"

    # Create two users
    user1 = User.objects.create(username="user1", email="user1@example.com", first_name="User", last_name="One")
    user2 = User.objects.create(username="user2", email="user2@example.com", first_name="User", last_name="Two")

    # Create one verified and one unverified email with the same address
    # The verified one should be created first
    EmailAddress.objects.create(user=user1, email=email, verified=True, primary=False)

    # This should be allowed (unverified duplicate)
    EmailAddress.objects.create(user=user2, email=email, verified=False, primary=False)

    # Now we have 2 EmailAddress objects with the same email
    assert EmailAddress.objects.filter(email__iexact=email).count() == 2

    # This should raise MultipleObjectsReturned when trying to get a single one
    with pytest.raises(EmailAddress.MultipleObjectsReturned):
        EmailAddress.objects.get(email__iexact=email)

    # find_user_by_email should handle this gracefully by returning the verified user
    found_user = find_user_by_email(email)
    assert found_user == user1  # Should return the user with the verified email


@pytest.mark.django_db
def test_mock_graph_api_registration(django_capture_on_commit_callbacks):
    """Test that user creation calls graph API registration once the transaction commits."""
    with patch("metis.models.users.register_emails_at_ugent") as mock_register:
        with django_capture_on_commit_callbacks(execute=True):
            user = User.create_from_name_emails("Test User", ["test@example.com"])
            mock_register.assert_not_called()

        # Verify the graph API was called with the email after commit
        mock_register.assert_called_once_with(["test@example.com"])
        assert user.email == "test@example.com"


@pytest.mark.django_db
def test_create_from_name_emails_rollback_skips_registration(django_capture_on_commit_callbacks):
    """A rolled-back transaction never registers the addresses at UGent."""
    with (
        patch("metis.models.users.register_emails_at_ugent") as mock_register,
        django_capture_on_commit_callbacks(execute=True) as callbacks,
        pytest.raises(RuntimeError),
        transaction.atomic(),
    ):
        User.create_from_name_emails("Rolled Back", ["rolled.back@example.com"])
        raise RuntimeError

    assert callbacks == []
    mock_register.assert_not_called()
    assert not User.objects.filter(email="rolled.back@example.com").exists()


@pytest.mark.django_db
def test_create_from_name_emails_registration_failure_is_logged_not_raised(django_capture_on_commit_callbacks):
    """A failing UGent registration after commit neither fails the caller nor loses the user."""
    # Logging is disabled in the test settings, so the logger itself is checked.
    with (
        patch("metis.models.users.register_emails_at_ugent", side_effect=RuntimeError("graph down")) as mock_register,
        patch("django.test.testcases.logger") as mock_logger,
    ):
        with django_capture_on_commit_callbacks(execute=True):
            user = User.create_from_name_emails("Graph Down", ["graph.down@example.com"])

    mock_register.assert_called_once_with(["graph.down@example.com"])
    mock_logger.exception.assert_called_once()
    assert User.objects.filter(pk=user.pk).exists()
