import datetime
import logging
import os
from types import TracebackType
from typing import TYPE_CHECKING, NamedTuple, Self

import requests
from allauth.socialaccount.models import SocialApp
from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.utils import timezone

from metis.services.mailer import clean_shared_email, sanitize_addresses


if TYPE_CHECKING:
    from metis.models.users import User


logger = logging.getLogger(__name__)


class GraphToken(NamedTuple):
    """Represents an access token for the Microsoft Graph API.

    :param token_type: The type of the token.
    :param access_token: The access token.
    :param expires_at: The datetime at which the token expires.
    """

    token_type: str
    access_token: str
    expires_at: datetime.datetime

    def has_expired(self) -> bool:
        """Check if the token has expired.

        :returns: A boolean indicating whether the token has expired.
        """
        return self.expires_at < datetime.datetime.now()


class GraphAPI:
    """A class for interacting with the Microsoft Graph API."""

    ugent_verified_domains = {"ugent.be"}
    pending_invitation_expiration = 180  # the time in days after which an invitation expires (if not used)
    inactive_account_expiration = 900  # the time in days after which an inactive account is disabled

    def __init__(self, *, client_id: str | None = None, secret: str | None = None) -> None:
        if not client_id or not secret:  # useful for testing
            try:
                app = SocialApp.objects.get(provider="ugent")
                client_id = app.client_id
                secret = app.secret
            except SocialApp.DoesNotExist as exc:
                raise RuntimeError("UGent Azure app not configured") from exc

        self.tenant_id: str = os.environ["UGENT_TENANT_ID"]
        self.client_id: str = client_id
        self.client_secret: str = secret
        self._token: GraphToken | None = None

    def __enter__(self) -> Self:
        self.session = requests.Session()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.session.close()

    def _get_token(self) -> GraphToken:
        """Get an access token for the Microsoft Graph API.

        :returns: A GraphToken object containing the access token and token type.
        :raises requests.HTTPError: If the request to the Graph API fails.
        """
        if self._token and not self._token.has_expired():
            return self._token

        response = self.session.post(
            f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token",
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "scope": "https://graph.microsoft.com/.default",
            },
        )
        response.raise_for_status()
        response_data = response.json()

        self._token = GraphToken(
            token_type=response_data["token_type"],
            access_token=response_data["access_token"],
            expires_at=datetime.datetime.now() + datetime.timedelta(seconds=response_data["expires_in"] - 60),
        )

        return self._token

    def find_user_by_email(self, email: str) -> tuple[str | None, bool]:
        """Find a user in Azure AD by their email address.

        :param email: The email address of the user to find.
        :returns: A tuple containing the user's id and status (enabled), or (None, False) if the user was not found.
        :raises requests.HTTPError: If the request to the Graph API fails.
        """
        email = clean_shared_email(email)
        token = self._get_token()
        response = self.session.get(
            "https://graph.microsoft.com/v1.0/users",
            headers={"Authorization": f"{token.token_type} {token.access_token}"},
            params={"$filter": f"mail eq '{email}'", "$select": "id,accountEnabled"},
        )
        response.raise_for_status()
        response_data = response.json()

        return (
            (response_data["value"][0]["id"], response_data["value"][0]["accountEnabled"])
            if response_data["value"]
            else (None, False)
        )

    def register_email(self, email: str, *, send_invitation: bool = False) -> tuple[bool, str, bool]:
        """Register a new email address and (optionally) sends an invitation to join the Metis platform.

        :param email: The email address to register.
        :param send_invitation: Whether or not to send an invitation email. Defaults to False.
        :returns: A tuple containing a boolean indicating success or failure, a user id, and account enabled status.
        :raises requests.HTTPError: If the request to the Graph API fails.
        """
        email = clean_shared_email(email)

        existing_user_id, enabled = self.find_user_by_email(email)
        if existing_user_id:
            return False, existing_user_id, enabled

        # skip registration for verified UGent domains
        # these are probably generic emails that are not in Azure AD but will return a 400 error anyway

        if email.split("@")[-1] in self.ugent_verified_domains:
            return False, "-", False

        token = self._get_token()
        response = self.session.post(
            "https://graph.microsoft.com/v1.0/invitations",
            headers={"Authorization": f"{token.token_type} {token.access_token}"},
            json={
                "invitedUserEmailAddress": email,
                "inviteRedirectUrl": "https://metis.ugent.be/",
                "sendInvitationMessage": send_invitation,
            },
        )

        try:
            response.raise_for_status()
        except requests.HTTPError as exc:
            error = response.json().get("error", {})
            if error.get("code") == "BadRequest" and (
                "group email address" in (error_msg := error.get("message", "").lower())
                or "neither accepted nor pending" in error_msg
            ):
                raise ValueError(error.get("message")) from exc
            raise exc

        return True, response.json()["invitedUser"]["id"], True

    @classmethod
    def user_invitation_expired(cls, user: User) -> bool:
        """Check if a user account invitation could be expired at UGent.

        :param user: The user to check.
        :returns: A boolean indicating whether the user's invitation might have expired.
        """
        expired_at = timezone.now() - datetime.timedelta(days=cls.pending_invitation_expiration)
        return not user.last_login and user.date_joined < expired_at

    @classmethod
    def user_is_inactive(cls, user: User) -> bool:
        """Check if a user account could be inactive at UGent.

        :param user: The user to check.
        :returns: A boolean indicating whether the user's account might be inactive.
        """
        expired_at = timezone.now() - datetime.timedelta(days=cls.inactive_account_expiration)
        return bool(user.last_login) and user.last_login < expired_at


def register_emails_at_ugent(emails: list[str]) -> None:
    """Register one or more email addresses on the UGent tenant.

    Invalid addresses are skipped: the Graph API rejects them with a 400.

    :param emails: The email addresses to register.
    """
    emails = sanitize_addresses(emails)

    if settings.ENV != "production":
        print("Emails registered only on production:", emails)
        return

    with GraphAPI() as graph:
        for email in emails:
            _, _, enabled = graph.register_email(email)
            if not enabled:
                logger.warning(f"Email disabled at UGent: {email}", extra={"email": email})


def reregister_inactive_users(user_ids: list[int]) -> None:
    """Re-register users who haven't logged in for more than 3 months.

    Users who are inactive may have their email deactivated by UGent and need to be re-registered.

    :param user_ids: List of user IDs to check and potentially re-register.
    """
    if not user_ids:
        return

    from metis.models.users import User

    three_months_ago = timezone.now() - datetime.timedelta(days=90)
    users_to_reregister = User.objects.filter(id__in=user_ids, last_login__lt=three_months_ago) | User.objects.filter(
        id__in=user_ids,
        last_login__isnull=True,
        date_joined__lt=timezone.now() - datetime.timedelta(days=GraphAPI.pending_invitation_expiration),
    )

    if not users_to_reregister.exists():
        return

    if settings.ENV != "production":
        print(f"Would re-register {users_to_reregister.count()} users:", [u.email for u in users_to_reregister])
        return

    with GraphAPI() as graph:
        for user in users_to_reregister:
            if not user.email:
                continue

            try:
                validate_email(user.email)
            except DjangoValidationError:
                logger.warning(
                    f"Skipping re-registration for invalid email: {user.email} (ID: {user.pk})",
                    extra={"user_id": user.pk, "email": user.email},
                )
                continue

            try:
                user_id, enabled = graph.find_user_by_email(user.email)

                if user_id and enabled:
                    continue

                graph.register_email(user.email, send_invitation=False)
                logger.warning(
                    f"User re-registered at UGent: {user.email} (ID: {user.pk})",
                    extra={"user_id": user.pk, "email": user.email},
                )
            except ValueError as e:
                # Expected Azure AD rejection (user state can't accept a re-invite).
                # Not actionable — keep visible in logs, don't alert as error.
                logger.warning(
                    f"Failed to re-register user {user.email} (ID: {user.pk}): {e}",
                    extra={"user_id": user.pk, "email": user.email},
                )
            except requests.HTTPError:
                logger.exception(
                    f"Failed to re-register user {user.email} (ID: {user.pk})",
                    extra={"user_id": user.pk, "email": user.email},
                )
