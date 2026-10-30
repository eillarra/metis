"""Guards for settings whose value depends on how they are merged across environments."""

from typing import TYPE_CHECKING, Any

import pytest
from django.template import EngineHandler


if TYPE_CHECKING:
    from pytest_django.fixtures import Settings


@pytest.mark.unit
@pytest.mark.parametrize(("debug", "expected"), [(True, True), (False, False)])
def test_templates_engine_debug_follows_settings(debug: bool, settings: Settings, expected: bool) -> None:
    """The template engine reads ``debug`` from settings, not from a literal.

    Hard-coding it in ``TEMPLATES[0]["OPTIONS"]`` froze the value at import time:
    ``base.py`` is imported while ``DEBUG`` is still ``True``, and ``production.py``
    only turns it off afterwards, so the engine kept compiling templates with the
    debug lexer in production.
    """
    settings.DEBUG = debug
    templates: list[dict[str, Any]] = [{**settings.TEMPLATES[0], "DIRS": []}]
    settings.TEMPLATES = templates

    assert EngineHandler(settings.TEMPLATES)["django"].engine.debug == expected
