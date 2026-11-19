"""Tests for EmailLog model."""

import pytest
from django.utils import timezone

from metis.models import EmailLog
from tests._factories import EmailLogFactory, InternshipFactory


@pytest.mark.django_db
class TestEmailLogInternship:
    """Tests for the internship linked through an `internship.id:` tag."""

    def test_internship_returns_the_tagged_internship(self, t_project):
        """The internship.id tag resolves to the internship of the project."""
        internship = InternshipFactory(project=t_project)
        email = EmailLogFactory(project=t_project, tags=[f"internship.id:{internship.id}"])

        assert email.internship == internship

    def test_internship_is_none_without_a_tag(self, t_project):
        """An email without an internship.id tag has no internship."""
        email = EmailLogFactory(project=t_project, tags=["_type:certificate"])

        assert email.internship is None

    def test_internship_is_none_for_an_unknown_id(self, t_project):
        """A tag pointing to a missing internship yields None."""
        email = EmailLogFactory(project=t_project, tags=["internship.id:999999"])

        assert email.internship is None

    def test_internship_is_none_without_a_project(self):
        """An email without a project has no internship."""
        email = EmailLogFactory(project=None, tags=["internship.id:1"])

        assert email.internship is None


@pytest.mark.django_db
class TestEmailLogResend:
    """Tests for EmailLog.resend() and related helpers."""

    def test_resend_raises_when_not_sent(self, t_project):
        """resend() raises ValueError when sent_at is None."""
        email = EmailLogFactory(project=t_project, sent_at=None)

        with pytest.raises(ValueError, match="not been sent"):
            email.resend()

    def test_resend_creates_queued_duplicate_with_resend_tag(self, t_project):
        """resend() returns a new EmailLog with sent_at=None and a _resend.id tag."""
        original = EmailLogFactory(
            project=t_project,
            sent_at=timezone.now(),
            tags=["_type:certificate", "user.id:42"],
        )

        new_email = original.resend()

        assert new_email.id != original.id
        assert new_email.sent_at is None
        assert new_email.subject == original.subject
        assert new_email.to == original.to
        assert new_email.from_email == original.from_email
        assert new_email.bcc == original.bcc
        assert new_email.reply_to == original.reply_to
        assert new_email.body == original.body
        assert new_email.project == original.project
        # resend tag added
        assert f"_resend.id:{original.id}" in new_email.tags
        # original tags preserved
        assert "_type:certificate" in new_email.tags
        assert "user.id:42" in new_email.tags

    def test_resend_raises_when_queued_resend_exists(self, t_project):
        """resend() raises ValueError when a queued resend already exists."""
        original = EmailLogFactory(project=t_project, sent_at=timezone.now())
        # Create a queued resend manually
        EmailLog.objects.create(
            project=t_project,
            from_email=original.from_email,
            to=list(original.to),
            bcc=list(original.bcc),
            reply_to=list(original.reply_to),
            subject=original.subject,
            body=original.body,
            sent_at=None,
            tags=list(original.tags) + [f"_resend.id:{original.id}"],
        )

        with pytest.raises(ValueError, match="already exists"):
            original.resend()


@pytest.mark.django_db
class TestEmailLogHasQueuedResend:
    """Tests for EmailLog.has_queued_resend()."""

    def test_returns_false_when_no_queued_resend(self, t_project):
        """has_queued_resend() returns False when no queued resend exists."""
        original = EmailLogFactory(project=t_project, sent_at=timezone.now())
        assert original.has_queued_resend() is False

    def test_returns_true_when_queued_resend_exists(self, t_project):
        """has_queued_resend() returns True when a queued resend exists."""
        original = EmailLogFactory(project=t_project, sent_at=timezone.now())
        EmailLog.objects.create(
            project=t_project,
            from_email=original.from_email,
            to=list(original.to),
            bcc=list(original.bcc),
            reply_to=list(original.reply_to),
            subject=original.subject,
            body=original.body,
            sent_at=None,
            tags=[f"_resend.id:{original.id}"],
        )

        assert original.has_queued_resend() is True

    def test_returns_false_when_resend_already_sent(self, t_project):
        """has_queued_resend() returns False when the resend has already been sent."""
        original = EmailLogFactory(project=t_project, sent_at=timezone.now())
        EmailLog.objects.create(
            project=t_project,
            from_email=original.from_email,
            to=list(original.to),
            bcc=list(original.bcc),
            reply_to=list(original.reply_to),
            subject=original.subject,
            body=original.body,
            sent_at=timezone.now(),
            tags=[f"_resend.id:{original.id}"],
        )

        assert original.has_queued_resend() is False


@pytest.mark.django_db
class TestEmailLogIsResent:
    """Tests for EmailLog.is_resent property."""

    def test_returns_false_when_no_resend_tag(self, t_project):
        """is_resent returns False when no _resend.id tag is present."""
        email = EmailLogFactory(project=t_project, tags=["_type:certificate"])
        assert email.is_resent is False

    def test_returns_true_when_resend_tag_present(self, t_project):
        """is_resent returns True when a _resend.id tag is present."""
        email = EmailLogFactory(project=t_project, tags=["_type:certificate", "_resend.id:42"])
        assert email.is_resent is True


@pytest.mark.django_db
class TestEmailLogGetOriginalEmailId:
    """Tests for EmailLog.get_original_email_id()."""

    def test_returns_none_when_no_resend_tag(self, t_project):
        """get_original_email_id() returns None when no _resend.id tag is present."""
        email = EmailLogFactory(project=t_project, tags=["_type:certificate"])
        assert email.get_original_email_id() is None

    def test_returns_id_from_resend_tag(self, t_project):
        """get_original_email_id() returns the int id from the _resend.id tag."""
        email = EmailLogFactory(project=t_project, tags=["_type:certificate", "_resend.id:123"])
        assert email.get_original_email_id() == 123

    def test_returns_none_on_invalid_resend_tag(self, t_project):
        """get_original_email_id() returns None when the _resend.id tag has no valid id."""
        email = EmailLogFactory(project=t_project, tags=["_type:certificate", "_resend.id:abc"])
        assert email.get_original_email_id() is None
