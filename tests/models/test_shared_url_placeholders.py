"""Tests for graceful `[code]` placeholders in shared URL tags.

A template referencing a file type or document type that does not exist for the
object being emailed must render a visible `[code]` placeholder instead of
raising, so the email still sends.
"""

import pytest

from tests._factories import InternshipFactory, ProjectFactory


@pytest.mark.django_db
def test_get_shared_url_missing_file_type_returns_placeholder():
    """`get_shared_url_{category}` returns `[category]` when no file exists."""
    project = ProjectFactory()
    assert project.get_shared_url_stagegids() == "[stagegids]"


@pytest.mark.django_db
def test_internship_get_shared_document_url_missing_returns_placeholder():
    """`get_shared_document_url_{code}` returns `[code]` when the document type is missing."""
    internship = InternshipFactory()
    assert internship.get_shared_document_url_CERTIFICATE() == "[CERTIFICATE]"
