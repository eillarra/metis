"""Tests for graceful `#not-found-{code}` placeholders in shared URL tags.

A template referencing a file type or document type that does not exist for the
object being emailed must render a visible `#not-found-{code}` placeholder
instead of raising, so the email still sends. The `#`-prefixed format avoids
conflicts with markdown link syntax `[text]({{ tag }})`.
"""

import pytest
from django.contrib.sites.models import Site

from metis.models.rel.files import _absolute_url
from tests._factories import InternshipFactory, ProjectFactory


@pytest.mark.django_db
def test_get_shared_url_missing_file_type_returns_placeholder():
    """`get_shared_url_{category}` returns `#not-found-{category}` when no file exists."""
    project = ProjectFactory()
    assert project.get_shared_url_stagegids() == "#not-found-stagegids"


@pytest.mark.django_db
def test_internship_get_shared_document_url_missing_returns_placeholder():
    """`get_shared_document_url_{code}` returns `#not-found-{code}` when the code is not in education config."""
    internship = InternshipFactory()
    assert internship.get_shared_document_url_CERTIFICATE() == "#not-found-CERTIFICATE"


@pytest.mark.django_db
def test_internship_get_shared_document_url_with_config_returns_absolute_url():
    """`get_shared_document_url_{code}` returns an absolute URL when the code IS in education config."""
    internship = InternshipFactory()
    internship.education.config = internship.education.config or {}
    internship.education.config["generated_document_types"] = [
        {"code": "affiche", "title": {"nl": "Affiche", "en": "Poster"}},
    ]
    internship.education.save()

    url = internship.get_shared_document_url_affiche()
    assert url.startswith("https://")
    assert "affiche" in url


@pytest.mark.django_db
def test_absolute_url_builds_from_current_site():
    """`_absolute_url` prefixes a relative path with the current Site domain."""
    site = Site.objects.get_current()
    site.domain = "metis.ugent.be"
    site.save()
    # Site.objects.get_current() memoizes in a module-level SITE_CACHE that is
    # not cleared on save(), so clear it to observe the new domain.
    Site.objects.clear_cache()

    assert _absolute_url("/shared/abc/secret/file.pdf") == "https://metis.ugent.be/shared/abc/secret/file.pdf"


def test_absolute_url_passes_through_absolute_urls():
    """`_absolute_url` leaves already-absolute URLs untouched (no DB needed)."""
    assert _absolute_url("https://example.com/x") == "https://example.com/x"
    assert _absolute_url("http://example.com/y") == "http://example.com/y"
