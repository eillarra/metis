from typing import TYPE_CHECKING

from allauth.account.models import EmailAddress
from allauth.socialaccount.signals import pre_social_login
from django.contrib.auth.models import AbstractUser
from django.db import IntegrityError, transaction
from django.dispatch import receiver
from django.utils.crypto import get_random_string
from django.utils.functional import cached_property

from metis.services.graph import register_emails_at_ugent
from metis.utils.emails import validate_email_address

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
        try:
            return self.socialaccount_set.all()[0].uid  # type: ignore
        except IndexError:
            return None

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
                def register() -> None:
                    register_emails_at_ugent(emails)

                # Robust: a failing registration is logged and must not fail a request that is already committed.
                transaction.on_commit(register, robust=True)

            return user
        except IntegrityError:
            for email in emails:
                existing_user = find_user_by_email(email)
                if existing_user:
                    return existing_user
            raise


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
