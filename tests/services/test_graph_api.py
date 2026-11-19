import logging
import os
from datetime import timedelta
from unittest import mock

import responses
from django.utils import timezone

from metis.services.graph import GraphAPI, register_emails_at_ugent, reregister_inactive_users
from tests._factories import UserFactory


@mock.patch.dict(os.environ, {"UGENT_TENANT_ID": "tenant_id"})
@responses.activate
def test_get_token():
    """Test getting an access token for the Microsoft Graph API."""
    responses.add(
        responses.POST,
        "https://login.microsoftonline.com/tenant_id/oauth2/v2.0/token",
        json={
            "token_type": "Bearer",
            "access_token": "mock_access_token",
            "expires_in": 3600,
        },
        status=200,
    )

    with GraphAPI(client_id="client_id", secret="secret") as api:
        token = api._get_token()

    assert token.token_type == "Bearer"
    assert token.access_token == "mock_access_token"
    assert token.has_expired() is False

    responses.add(
        responses.GET,
        "https://graph.microsoft.com/v1.0/users",
        json={
            "value": [
                {
                    "id": "mock_id",
                    "accountEnabled": True,
                }
            ]
        },
        status=200,
    )

    with GraphAPI(client_id="client_id", secret="secret") as api:
        user_id, status = api.find_user_by_email("mock@emai.l")

    assert user_id == "mock_id"
    assert status is True


@mock.patch.dict(os.environ, {"UGENT_TENANT_ID": "tenant_id"})
@mock.patch("metis.services.graph.settings.ENV", "development")
def test_reregister_inactive_users_non_production(db):
    """Test that reregister_inactive_users does nothing in non-production environments."""
    # Create users with different last_login times
    three_months_ago = timezone.now() - timedelta(days=91)
    recent_login = timezone.now() - timedelta(days=30)

    inactive_user = UserFactory(last_login=three_months_ago, email="inactive@test.be")
    active_user = UserFactory(last_login=recent_login, email="active@test.be")

    # Should not make any API calls in non-production
    reregister_inactive_users([inactive_user.pk, active_user.pk])

    # No assertions needed - test passes if no exceptions raised


@mock.patch.dict(os.environ, {"UGENT_TENANT_ID": "tenant_id"})
@mock.patch("metis.services.graph.settings.ENV", "production")
@responses.activate
def test_reregister_inactive_users_production(db):
    """Test that reregister_inactive_users re-registers inactive users in production."""
    # Create inactive user (>3 months since last login)
    three_months_ago = timezone.now() - timedelta(days=91)
    inactive_user = UserFactory(last_login=three_months_ago, email="inactive@test.be")

    # Create active user (recent login)
    recent_login = timezone.now() - timedelta(days=30)
    active_user = UserFactory(last_login=recent_login, email="active@test.be")

    # Mock token request
    responses.add(
        responses.POST,
        "https://login.microsoftonline.com/tenant_id/oauth2/v2.0/token",
        json={"token_type": "Bearer", "access_token": "mock_token", "expires_in": 3600},
        status=200,
    )

    # Mock finding user (not found)
    responses.add(
        responses.GET,
        "https://graph.microsoft.com/v1.0/users",
        json={"value": []},
        status=200,
    )

    # Mock registration
    responses.add(
        responses.POST,
        "https://graph.microsoft.com/v1.0/invitations",
        json={"invitedUser": {"id": "azure_user_id"}},
        status=201,
    )

    # Mock SocialApp
    with mock.patch("metis.services.graph.SocialApp.objects.get") as mock_social_app:
        mock_app = mock.MagicMock()
        mock_app.client_id = "test_client"
        mock_app.secret = "test_secret"
        mock_social_app.return_value = mock_app

        # Call function
        reregister_inactive_users([inactive_user.pk, active_user.pk])

    # Should only process inactive user
    # Note: 2 calls to /users because register_email calls find_user_by_email first
    assert len([c for c in responses.calls if "/users" in c.request.url]) == 2
    assert len([c for c in responses.calls if "/invitations" in c.request.url]) == 1


@mock.patch.dict(os.environ, {"UGENT_TENANT_ID": "tenant_id"})
@mock.patch("metis.services.graph.settings.ENV", "production")
@responses.activate
def test_reregister_inactive_users_never_logged_in(db):
    """Test that users who never logged in with expired invitations are re-registered."""
    # Create user who never logged in and invitation expired (>180 days)
    long_ago = timezone.now() - timedelta(days=200)
    never_logged_in = UserFactory(last_login=None, date_joined=long_ago, email="never@test.be")

    # Mock token request
    responses.add(
        responses.POST,
        "https://login.microsoftonline.com/tenant_id/oauth2/v2.0/token",
        json={"token_type": "Bearer", "access_token": "mock_token", "expires_in": 3600},
        status=200,
    )

    # Mock finding user (not found)
    responses.add(
        responses.GET,
        "https://graph.microsoft.com/v1.0/users",
        json={"value": []},
        status=200,
    )

    # Mock registration
    responses.add(
        responses.POST,
        "https://graph.microsoft.com/v1.0/invitations",
        json={"invitedUser": {"id": "azure_user_id"}},
        status=201,
    )

    # Mock SocialApp
    with mock.patch("metis.services.graph.SocialApp.objects.get") as mock_social_app:
        mock_app = mock.MagicMock()
        mock_app.client_id = "test_client"
        mock_app.secret = "test_secret"
        mock_social_app.return_value = mock_app

        # Call function
        reregister_inactive_users([never_logged_in.pk])

    # Should process user with expired invitation
    # Note: 2 calls to /users because register_email calls find_user_by_email first
    assert len([c for c in responses.calls if "/users" in c.request.url]) == 2
    assert len([c for c in responses.calls if "/invitations" in c.request.url]) == 1


@mock.patch.dict(os.environ, {"UGENT_TENANT_ID": "tenant_id"})
@mock.patch("metis.services.graph.settings.ENV", "production")
@responses.activate
def test_reregister_inactive_users_already_enabled(db):
    """Test that users already enabled in Azure AD are not re-registered."""
    # Create inactive user
    three_months_ago = timezone.now() - timedelta(days=91)
    inactive_user = UserFactory(last_login=three_months_ago, email="enabled@test.be")

    # Mock token request
    responses.add(
        responses.POST,
        "https://login.microsoftonline.com/tenant_id/oauth2/v2.0/token",
        json={"token_type": "Bearer", "access_token": "mock_token", "expires_in": 3600},
        status=200,
    )

    # Mock finding user (found and enabled)
    responses.add(
        responses.GET,
        "https://graph.microsoft.com/v1.0/users",
        json={"value": [{"id": "azure_user_id", "accountEnabled": True}]},
        status=200,
    )

    # Mock SocialApp
    with mock.patch("metis.services.graph.SocialApp.objects.get") as mock_social_app:
        mock_app = mock.MagicMock()
        mock_app.client_id = "test_client"
        mock_app.secret = "test_secret"
        mock_social_app.return_value = mock_app

        # Call function
        reregister_inactive_users([inactive_user.pk])

    # Should only check user status, no registration
    assert len([c for c in responses.calls if "/users" in c.request.url]) == 1
    assert len([c for c in responses.calls if "/invitations" in c.request.url]) == 0


@mock.patch.dict(os.environ, {"UGENT_TENANT_ID": "tenant_id"})
@mock.patch("metis.services.graph.settings.ENV", "production")
@responses.activate
def test_reregister_inactive_users_rejection_logged_as_warning(db, caplog):
    """Regression METIS-BACKEND-87: expected Azure rejections are warnings, not errors."""
    inactive_user = UserFactory(last_login=timezone.now() - timedelta(days=91), email="rejected@test.be")

    responses.add(
        responses.POST,
        "https://login.microsoftonline.com/tenant_id/oauth2/v2.0/token",
        json={"token_type": "Bearer", "access_token": "mock_token", "expires_in": 3600},
        status=200,
    )
    responses.add(
        responses.GET,
        "https://graph.microsoft.com/v1.0/users",
        json={"value": []},
        status=200,
    )
    responses.add(
        responses.POST,
        "https://graph.microsoft.com/v1.0/invitations",
        json={"error": {"code": "BadRequest", "message": "UserState is neither accepted nor pending."}},
        status=412,
    )

    with mock.patch("metis.services.graph.SocialApp.objects.get") as mock_social_app:
        mock_app = mock.MagicMock()
        mock_app.client_id = "test_client"
        mock_app.secret = "test_secret"
        mock_social_app.return_value = mock_app

        # settings.test calls logging.disable(); re-enable for this assertion.
        logging.disable(logging.NOTSET)
        try:
            reregister_inactive_users([inactive_user.pk])
        finally:
            logging.disable()

    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert any("rejected@test.be" in r.message for r in warnings)
    assert errors == []


@mock.patch.dict(os.environ, {"UGENT_TENANT_ID": "tenant_id"})
@mock.patch("metis.services.graph.settings.ENV", "production")
@responses.activate
def test_reregister_inactive_users_skips_invalid_email(db):
    """Regression METIS-BACKEND-8M: an invalid address is skipped instead of hitting Graph with a 400."""
    inactive_user = UserFactory(last_login=timezone.now() - timedelta(days=91), email="laure.decreton@ugent.be>")

    responses.add(
        responses.POST,
        "https://login.microsoftonline.com/tenant_id/oauth2/v2.0/token",
        json={"token_type": "Bearer", "access_token": "mock_token", "expires_in": 3600},
        status=200,
    )

    with mock.patch("metis.services.graph.SocialApp.objects.get") as mock_social_app:
        mock_app = mock.MagicMock()
        mock_app.client_id = "test_client"
        mock_app.secret = "test_secret"
        mock_social_app.return_value = mock_app

        reregister_inactive_users([inactive_user.pk])

    assert len([c for c in responses.calls if "/users" in c.request.url]) == 0
    assert len([c for c in responses.calls if "/invitations" in c.request.url]) == 0


@mock.patch("metis.services.graph.settings.ENV", "development")
def test_register_emails_at_ugent_non_production_makes_no_api_calls(capsys):
    """Outside production the addresses are only printed, without touching the Graph API."""
    register_emails_at_ugent(["valid@example.com"])

    assert "valid@example.com" in capsys.readouterr().out


@mock.patch.dict(os.environ, {"UGENT_TENANT_ID": "tenant_id"})
@mock.patch("metis.services.graph.settings.ENV", "production")
@responses.activate
def test_register_emails_at_ugent_skips_invalid_email(db):
    """Regression METIS-BACKEND-8M: register_emails_at_ugent filters out invalid addresses."""
    from metis.services.graph import register_emails_at_ugent

    responses.add(
        responses.POST,
        "https://login.microsoftonline.com/tenant_id/oauth2/v2.0/token",
        json={"token_type": "Bearer", "access_token": "mock_token", "expires_in": 3600},
        status=200,
    )
    responses.add(
        responses.GET,
        "https://graph.microsoft.com/v1.0/users",
        json={"value": []},
        status=200,
    )
    responses.add(
        responses.POST,
        "https://graph.microsoft.com/v1.0/invitations",
        json={"invitedUser": {"id": "azure_user_id"}},
        status=201,
    )

    with mock.patch("metis.services.graph.SocialApp.objects.get") as mock_social_app:
        mock_app = mock.MagicMock()
        mock_app.client_id = "test_client"
        mock_app.secret = "test_secret"
        mock_social_app.return_value = mock_app

        register_emails_at_ugent(["laure.decreton@ugent.be>", "valid@example.com"])

    invitations = [c for c in responses.calls if "/invitations" in c.request.url]
    assert len(invitations) == 1
    assert b"valid@example.com" in invitations[0].request.body
