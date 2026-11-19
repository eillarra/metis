from typing import TYPE_CHECKING

from allauth.account.models import EmailAddress
from allauth.socialaccount.signals import pre_social_login
from django.contrib.auth.models import AbstractUser
from django.db import IntegrityError, transaction
from django.db.models import Q, QuerySet
from django.dispatch import receiver
from django.utils.crypto import get_random_string
from django.utils.functional import cached_property

from metis.services.graph import register_emails_at_ugent
from metis.utils.emails import MAX_EMAIL_LENGTH, split_mailbox, validate_email_address
from metis.utils.names import name_slug, name_words, names_match

from .rel import AddressesMixin, LinksMixin, PhoneNumbersMixin


if TYPE_CHECKING:
    from .rel.files import File


class User(AddressesMixin, PhoneNumbersMixin, LinksMixin, AbstractUser):
    """Custom user model."""

    def __str__(self) -> str:
        return f"{self.username} ({self.name})"

    def can_be_managed_by(self, user: User) -> bool:
        """Check if the user can be managed by an user instance."""
        return user.is_superuser or user == self

    def has_file_access(self, file: File) -> bool:
        """Check if the user has access to a specific file."""
        return file.is_accessible_by_user(self)

    @property
    def name(self) -> str:
        """Name of the user."""
        return self.get_full_name() or self.username

    @cached_property
    def ugent_id(self) -> str | None:
        """UGent ID of the user."""
        # Truthiness (not `.first()`) keeps a prefetched socialaccount_set on its cache.
        accounts = self.socialaccount_set.all()  # type: ignore
        return accounts[0].uid if accounts else None

    @property
    def photo_url(self) -> str | None:
        """URL to the student's photo."""
        # TODO: this is currently taken from SPARTA, but should be taken from OASIS / DICT in the future
        # TODO: this is not protected on SPARTA, but it should
        return f"https://sparta.ugent.be/_Document/PersonImage/{self.ugent_id}.jpeg" if self.ugent_id else None

    @property
    def reverse_name(self) -> str:
        """Name in reverse order, e.g. 'Doe, John'."""
        return f"{self.last_name}, {self.first_name}"

    @property
    def is_contact(self) -> bool:
        """Return True if the user is a contact person for a place."""
        return self.contact_set.exists()  # type: ignore

    @property
    def is_office_member(self) -> bool:
        """Return True if the user is a member of a education office."""
        return self.education_set.exists()  # type: ignore

    @property
    def is_student(self) -> bool:
        """Return True if the user is a student in any project."""
        return self.student_set.exists()  # type: ignore

    @property
    def is_supervisor(self) -> bool:
        """Return True if the user is a supervisor in any project."""
        return self.supervisor_set.exists()  # type: ignore

    @classmethod
    def bot(cls) -> User:
        """Shortcut to return the bot user."""
        return cls.objects.get(username="metis")

    @classmethod
    def create_from_name_emails(cls, name: str, emails: list[str], register_at_ugent: bool = True) -> User:
        """Create a user from a name and a list of emails.

        Handles race conditions by checking if a user already exists
        with any of the provided emails before creating a new one.

        :param name: The full name of the user.
        :param emails: List of email addresses for the user.
        :param register_at_ugent: Whether to register emails at UGent tenant (default True).
        :raises ValueError: If no email address is given.
        :raises InvalidEmailError: If an email address is invalid.
        """
        if not emails or not all(emails):
            raise ValueError("At least one email is required")

        # Reject malformed addresses at the source: they poison the user record,
        # the EmailAddress table and the email send queue.
        emails = [validate_email_address(email) for email in emails]
        primary_email = emails[0]

        for email in emails:
            existing_user = find_user_by_email(email)
            if existing_user:
                return existing_user

        username = primary_email.split("@")[0]

        if cls.objects.filter(username=username).exists():
            username = f"{username}.{get_random_string(4)}"

        try:
            # Savepoint: when called inside a transaction, the race below must not poison it.
            with transaction.atomic():
                user = cls.objects.create(
                    username=username,
                    password=f"!{get_random_string(40)}",  # not a usable password, they will use UGent OAuth anyway
                    first_name=name.split()[0],
                    last_name=" ".join(name.split()[1:]),
                    email=primary_email,
                )

                for email in emails:
                    EmailAddress.objects.create(user=user, email=email, verified=False, primary=email == primary_email)

            if register_at_ugent:
                # After commit: a rolled-back request must not leave addresses registered at UGent.
                # Robust: a failing registration is logged and must not fail a request that is already committed.
                transaction.on_commit(lambda: register_emails_at_ugent(emails), robust=True)

            return user
        except IntegrityError:
            for email in emails:
                existing_user = find_user_by_email(email)
                if existing_user:
                    return existing_user
            raise

    @classmethod
    def find_or_create_from_name_email(cls, name: str, email: str) -> User:
        """Find the user with a name and an email address, or create one.

        People can share a mailbox: the education office then gives each of them an alias of the address,
        `address++part@fld.com`, that is delivered to `address@fld.com`. So the user is the one of the users of the
        mailbox (see `find_mailbox_users`) that has the name, and only the same name will do once the mailbox is
        shared (see `names_match`). When none of them has it, the name is someone else's: they get a user with an
        alias of their own. Aliases are not real addresses, so they are not registered at UGent.

        :param name: The full name of the person.
        :param email: Their email address.
        :returns: The user.
        :raises InvalidEmailError: If the email address is invalid.
        :raises ValueError: If several users of the mailbox have the name, or if no alias of the mailbox fits in the
            address field.
        """
        email = validate_email_address(email)
        mailbox, domain = split_mailbox(email)
        users = list(find_mailbox_users(email).prefetch_related("emailaddress_set"))

        if not users:
            return cls.create_from_name_emails(name, [email], register_at_ugent="++" not in email)

        addresses = {user.email.lower() for user in users} | {
            address.email.lower() for user in users for address in user.emailaddress_set.all()
        }
        shared = len(users) > 1 or any(a.startswith(f"{mailbox}++") and a.endswith(f"@{domain}") for a in addresses)
        matches = [
            user
            for user in users
            if names_match(name, user.get_full_name(), strict=shared)
            or (not shared and not name_words(user.get_full_name()))  # the only user, and without a name to compare
        ]

        if len(matches) > 1:
            raise ValueError("Several people with this name use this email address: ask the education office.")

        if matches:
            return matches[0]

        # The alias has to fit in the address field, next to the mailbox and its domain.
        room = MAX_EMAIL_LENGTH - len(f"{mailbox}++@{domain}")

        if room < 1:
            raise ValueError("The email address is too long to make an alias for: ask the education office.")

        part = (name_slug(name)[: min(40, room)].strip(".") or "contact")[:room]
        alias, number = f"{mailbox}++{part}@{domain}", 1

        while alias in addresses:
            number += 1

            if room <= len(str(number)):
                raise ValueError("The email address is too long to make an alias for: ask the education office.")

            alias = f"{mailbox}++{part[: room - len(str(number))]}{number}@{domain}"

        return cls.create_from_name_emails(name, [alias], register_at_ugent=False)


def find_mailbox_users(*emails: str) -> QuerySet[User]:
    """Find the users of the mailboxes of email addresses (see `split_mailbox`).

    A user of a mailbox has its address, or a `+tag` or an alias of it, as email or in allauth.

    :param emails: Email addresses; those without a mailbox are left out.
    :returns: The users.
    """
    query = Q(pk__in=[])

    for email in emails:
        try:
            mailbox, domain = split_mailbox(email)
        except ValueError:
            continue

        for field in ("email", "emailaddress__email"):
            query |= Q(**{f"{field}__iexact": f"{mailbox}@{domain}"})
            query |= Q(**{f"{field}__istartswith": f"{mailbox}+", f"{field}__iendswith": f"@{domain}"})

    return User.objects.filter(query).distinct()


def find_user_by_email(email: str) -> User | None:
    """Find a user by email address.

    If multiple EmailAddress records exist with the same email,
    prioritize verified ones over unverified ones.
    """
    try:
        return EmailAddress.objects.get(email__iexact=email).user
    except EmailAddress.DoesNotExist:
        return None
    except EmailAddress.MultipleObjectsReturned:
        verified_email = EmailAddress.objects.filter(email__iexact=email, verified=True).first()

        if verified_email:
            return verified_email.user

        unverified_email = EmailAddress.objects.filter(email__iexact=email, verified=False).first()

        return unverified_email.user if unverified_email else None


@receiver(pre_social_login)
def link_to_existing_user(sender, request, sociallogin, **kwargs):
    """Link social login to existing user."""
    if sociallogin.is_existing:
        return

    try:
        email = sociallogin.account.extra_data["mail"]
        user = find_user_by_email(email)
        if user:
            EmailAddress.objects.filter(user=user, email__iexact=email).update(verified=True)
            sociallogin.connect(request, user)
    except KeyError:
        return
