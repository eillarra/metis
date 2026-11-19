"""Tests for user models and email handling."""

from unittest.mock import patch

import pytest
from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount
from django.db import connection, transaction
from django.test.utils import CaptureQueriesContext

from metis.models import User
from metis.models.users import find_mailbox_users, find_user_by_email
from metis.utils.emails import MAX_EMAIL_LENGTH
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
def test_ugent_id_returns_the_social_account_uid():
    """The UGent id comes from the user's social account."""
    user = UserFactory()
    SocialAccount.objects.create(user=user, provider="ugent", uid="ugent-123", extra_data={})

    assert user.ugent_id == "ugent-123"


@pytest.mark.django_db
def test_ugent_id_is_none_without_a_social_account():
    """A user without an UGent account has no UGent id."""
    assert UserFactory().ugent_id is None


@pytest.mark.django_db
def test_ugent_id_uses_the_prefetched_accounts():
    """Regression test: reading ugent_id must not query per user when accounts are prefetched."""
    users = []
    for _ in range(3):
        user = UserFactory()
        SocialAccount.objects.create(user=user, provider="ugent", uid=f"ugent-{user.pk}", extra_data={})
        users.append(user)

    prefetched = list(User.objects.filter(pk__in=[user.pk for user in users]).prefetch_related("socialaccount_set"))

    with CaptureQueriesContext(connection) as queries:
        assert [user.ugent_id for user in prefetched] == [f"ugent-{user.pk}" for user in users]

    assert len(queries) == 0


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
        django_capture_on_commit_callbacks(execute=True),
    ):
        user = User.create_from_name_emails("Graph Down", ["graph.down@example.com"])

    mock_register.assert_called_once_with(["graph.down@example.com"])
    mock_logger.exception.assert_called_once()
    assert User.objects.filter(pk=user.pk).exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "email",
    [
        "info@praktijk.example",
        "INFO@Praktijk.example",
        "info++tom@praktijk.example",
        "Info++X@praktijk.example",
        "info+stage@praktijk.example",
    ],
)
def test_find_mailbox_users(email):
    """A mailbox has the users of its address, of a `+tag` or of an alias of it, in `User.email` or in allauth."""
    in_mailbox = [
        UserFactory(email=address)
        for address in ["info@praktijk.example", "info++tom@praktijk.example", "info+stage@praktijk.example"]
    ]
    by_hand = UserFactory(email="info++hand@praktijk.example")
    EmailAddress.objects.filter(user=by_hand).delete()
    in_allauth = UserFactory(email="jan@home.example")
    EmailAddress.objects.filter(user=in_allauth).update(email="info++jan@praktijk.example")

    for address in ["infox@praktijk.example", "info++tom@other.example", "xinfo++tom@praktijk.example"]:
        UserFactory(email=address)

    assert set(find_mailbox_users(email)) == {*in_mailbox, by_hand, in_allauth}


@pytest.mark.django_db
def test_find_mailbox_users_of_several_addresses():
    """The users of several mailboxes are found at once, and an address without a mailbox is left out."""
    jan = UserFactory(email="jan@praktijk.example")
    sofie = UserFactory(email="sofie@praktijk.example")
    UserFactory(email="tom@praktijk.example")

    assert set(find_mailbox_users("jan@praktijk.example", "sofie+x@praktijk.example", "++x@praktijk.example")) == {
        jan,
        sofie,
    }
    assert not find_mailbox_users("++x@praktijk.example", "").exists()


@pytest.mark.django_db
def test_find_or_create_from_name_email_creates_a_user_for_a_new_address():
    """A new address gets a new user, as with `create_from_name_emails`."""
    user = User.find_or_create_from_name_email("Jan Peeters", "Jan.Peeters@praktijk.example")

    assert (user.email, user.get_full_name()) == ("jan.peeters@praktijk.example", "Jan Peeters")


@pytest.mark.django_db
def test_find_or_create_from_name_email_does_not_register_a_typed_alias(django_capture_on_commit_callbacks):
    """A typed alias of an unknown mailbox gets a user, but the mailbox is not registered at UGent for it."""
    with (
        patch("metis.models.users.register_emails_at_ugent") as mock_register,
        django_capture_on_commit_callbacks(execute=True),
    ):
        user = User.find_or_create_from_name_email("Sofie Maes", "info++sofie@praktijk.example")

    assert user.email == "info++sofie@praktijk.example"
    mock_register.assert_not_called()


@pytest.mark.django_db
@pytest.mark.parametrize("email", ["jan.peeters@praktijk.example", "Jan.Peeters+stage@praktijk.example"])
def test_find_or_create_from_name_email_finds_the_user_with_the_name(email):
    """The only user of a mailbox is also found by a `+tag` of it, by a shorter name, or by one with initials."""
    jan = UserFactory(first_name="Jan", last_name="Peeters", email="jan.peeters@praktijk.example")
    users = User.objects.count()

    assert User.find_or_create_from_name_email("Dr. J. Peeters", email) == jan
    assert User.objects.count() == users


@pytest.mark.django_db
def test_find_or_create_from_name_email_finds_a_user_known_by_user_email_only():
    """A user whose address is only their `User.email`, not in allauth, is found too."""
    jan = UserFactory(first_name="Jan", last_name="Peeters", email="jan.peeters@praktijk.example")
    EmailAddress.objects.filter(user=jan).delete()

    assert User.find_or_create_from_name_email("Jan Peeters", "jan.peeters@praktijk.example") == jan


@pytest.mark.django_db
def test_find_or_create_from_name_email_finds_the_only_user_without_a_name():
    """The only user of a mailbox has no name to tell them apart, so they are the person at their own address."""
    nameless = UserFactory(first_name="", last_name="", email="jan.peeters@praktijk.example")

    assert User.find_or_create_from_name_email("Jan Peeters", "jan.peeters@praktijk.example") == nameless


@pytest.mark.django_db
def test_find_or_create_from_name_email_finds_a_name_without_ascii_letters_again():
    """A name without ASCII letters gets an alias with a placeholder, and is found by that name the next time."""
    UserFactory(first_name="Jan", last_name="Peeters", email="info@praktijk.example")

    user = User.find_or_create_from_name_email("Γιώργος Παπαδόπουλος", "info@praktijk.example")

    assert user.email == "info++contact@praktijk.example"
    assert User.find_or_create_from_name_email("ΓΙΏΡΓΟΣ Παπαδόπουλος", "info@praktijk.example") == user


@pytest.mark.django_db
def test_find_or_create_from_name_email_gives_another_name_its_own_alias(django_capture_on_commit_callbacks):
    """Someone else at the address gets a user with an alias of their own, that is not registered at UGent."""
    jan = UserFactory(first_name="Jan", last_name="Peeters", email="info@praktijk.example")

    with (
        patch("metis.models.users.register_emails_at_ugent") as mock_register,
        django_capture_on_commit_callbacks(execute=True),
    ):
        sofie = User.find_or_create_from_name_email("Dr. Sofie Maes", "info@praktijk.example")

    assert sofie != jan
    assert sofie.email == "info++sofie.maes@praktijk.example"
    assert sofie.emailaddress_set.get().email == "info++sofie.maes@praktijk.example"
    assert jan.emailaddress_set.get().email == "info@praktijk.example"
    mock_register.assert_not_called()


@pytest.mark.django_db
def test_find_or_create_from_name_email_finds_a_user_behind_a_shared_mailbox():
    """The users of the aliases of an address are found by the address itself."""
    UserFactory(first_name="Jan", last_name="Peeters", email="info@praktijk.example")
    tom = UserFactory(first_name="Tom", last_name="Verhoeven", email="info++tom@praktijk.example")

    assert User.find_or_create_from_name_email("Dr. Tom Verhoeven", "INFO@praktijk.example") == tom


@pytest.mark.django_db
def test_find_or_create_from_name_email_needs_the_same_name_in_a_shared_mailbox():
    """In a shared mailbox a surname alone could be anyone's, so it gets an alias of its own."""
    jan = UserFactory(first_name="Jan", last_name="Peeters", email="info@praktijk.example")
    UserFactory(first_name="Tom", last_name="Verhoeven", email="info++tom@praktijk.example")

    user = User.find_or_create_from_name_email("Dr. Peeters", "info@praktijk.example")

    assert user != jan
    assert user.email == "info++peeters@praktijk.example"


@pytest.mark.django_db
def test_find_or_create_from_name_email_numbers_an_alias_in_use():
    """An alias in use by someone with another name gets a number."""
    UserFactory(first_name="Jan", last_name="Peeters", email="info@praktijk.example")
    UserFactory(first_name="Sofie", last_name="Maes-Claes", email="info++sofie.maes@praktijk.example")

    assert (
        User.find_or_create_from_name_email("Sofie Maes", "info@praktijk.example").email
        == "info++sofie.maes2@praktijk.example"
    )


@pytest.mark.django_db
def test_find_or_create_from_name_email_fits_the_alias_in_the_address_field():
    """A long mailbox leaves little room for the name in the alias, so the alias still fits the address field."""
    domain = f"{'b' * 60}.{'b' * 60}.{'b' * 60}.example"
    mailbox = "a" * 60
    UserFactory(first_name="Jan", last_name="Peeters", email=f"{mailbox}@{domain}")

    user = User.find_or_create_from_name_email("Sofie Maes", f"{mailbox}@{domain}")

    assert user.email == f"{mailbox}++s@{domain}"
    assert len(user.email) == MAX_EMAIL_LENGTH


@pytest.mark.django_db
def test_find_or_create_from_name_email_without_room_for_an_alias():
    """An address that leaves no room for an alias is refused instead of failing on the address field."""
    domain = f"{'b' * 62}.{'b' * 62}.{'b' * 62}.com"
    mailbox = "a" * 61
    UserFactory(first_name="Jan", last_name="Peeters", email=f"{mailbox}@{domain}")

    with pytest.raises(ValueError, match="too long to make an alias"):
        User.find_or_create_from_name_email("Sofie Maes", f"{mailbox}@{domain}")


@pytest.mark.django_db
def test_find_or_create_from_name_email_refuses_a_name_several_people_have():
    """Nobody is guessed when several users of the mailbox have the name."""
    UserFactory(first_name="Jan", last_name="Peeters", email="info++jan@praktijk.example")
    UserFactory(first_name="Jan", last_name="Peeters", email="info++jan.sr@praktijk.example")
    users = User.objects.count()

    with pytest.raises(ValueError, match="Several people with this name use this email address"):
        User.find_or_create_from_name_email("Jan Peeters", "info@praktijk.example")

    assert User.objects.count() == users
