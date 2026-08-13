"""Tests for schema-aware render_context behavior."""

import pytest

from metis.services.email_context import (
    GENERIC_SCHEMA,
    MissingContextKeyError,
    resolve_template_schema,
)
from metis.services.templating import render_context


@pytest.mark.django_db
def test_render_context_raises_on_missing_required_key():
    """render_context raises MissingContextKeyError when a required key is absent."""
    schema = resolve_template_schema("internship.approve")
    context = {"user": type("U", (), {"first_name": "Jane"})()}  # missing internship
    with pytest.raises(MissingContextKeyError):
        render_context("Hello {{ user.first_name }}", context, schema=schema)


@pytest.mark.django_db
def test_render_context_renders_when_required_keys_present():
    """render_context renders normally when all required keys are present."""
    schema = resolve_template_schema("internship.approve")
    context = {
        "user": type("U", (), {"first_name": "Jane"})(),
        "internship": type("I", (), {"start_date": "2026-01-01"})(),
    }
    result = render_context("Hello {{ user.first_name }}, start {{ internship.start_date }}", context, schema=schema)
    assert "Jane" in result
    assert "2026-01-01" in result


@pytest.mark.django_db
def test_render_context_no_schema_validates_nothing():
    """Without a schema, render_context performs no validation (back-compat)."""
    # No required_keys asserted, no MissingContextKeyError.
    result = render_context("Hello {{ user.first_name }}", {"user": type("U", (), {"first_name": "Jane"})()})
    assert "Jane" in result


@pytest.mark.django_db
def test_render_context_generic_schema_requires_only_user():
    """The generic fallback schema requires only `user`."""
    context = {"user": type("U", (), {"first_name": "Jane"})()}
    result = render_context("Hi {{ user.first_name }}", context, schema=GENERIC_SCHEMA)
    assert "Jane" in result
