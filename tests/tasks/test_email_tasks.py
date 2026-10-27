from unittest.mock import MagicMock, patch

import pytest

from metis.models.stages.questionings import Questioning
from metis.tasks.emails import schedule_questioning_email
from tests._factories import ContactFactory, UserFactory
from tests._factories.stages.project_places import ProjectPlaceFactory
from tests._factories.stages.questionings import QuestioningFactory


@pytest.mark.django_db
def test_schedule_questioning_85_email_links():
    """Test that questioning 85 generates emails with correct links."""
    # Setup data
    questioning = QuestioningFactory(
        id=85,
        type=Questioning.PROJECT_PLACE_INFORMATION,
        target_group="project_places",
        email_subject="Test Subject",
        email_body="Link 1: {{ base_url }}{{ confirm_uptodate_url }}\nLink 2: {{ base_url }}{{ place.get_office_url }}",
        pk=85,
    )

    project_place = ProjectPlaceFactory(project=questioning.project)

    # Create admin contacts for the place so emails are sent
    admin_user = UserFactory(email="admin@example.com")
    ContactFactory(place=project_place.place, user=admin_user, is_admin=True)
    other_admin_user = UserFactory(email="other-admin@example.com")
    ContactFactory(place=project_place.place, user=other_admin_user, is_admin=True)

    # Mock Site.objects.get_current() to return a predictable domain
    mock_site = MagicMock()
    mock_site.domain = "metis.ugent.be"

    # Mock schedule_email to inspect what's being sent
    # We patch Site where it is defined/imported in Django, which should affect the local import in the function
    with (
        patch("metis.tasks.emails.schedule_email") as mock_schedule_email,
        patch("django.contrib.sites.models.Site.objects.get_current", return_value=mock_site),
    ):
        schedule_questioning_email(questioning)

        # Verify
        assert mock_schedule_email.call_count == 2
        bodies = [call.kwargs["text_content"] for call in mock_schedule_email.call_args_list]

        # Verify Link 1 (Confirmation URL), signed per admin so the confirmation records who it was
        confirm_urls = {
            f"https://metis.ugent.be{questioning.get_confirm_uptodate_url(project_place, user=admin)}"
            for admin in (admin_user, other_admin_user)
        }
        assert len(confirm_urls) == 2
        for confirm_url in confirm_urls:
            assert any(confirm_url in body for body in bodies)

        # Verify Link 2 (Office URL)
        office_url = project_place.place.get_office_url()
        expected_link_2 = f"https://metis.ugent.be{office_url}"
        assert all(expected_link_2 in body for body in bodies)
