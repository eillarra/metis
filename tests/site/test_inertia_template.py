"""Regression tests for the Inertia.js v3 first-load template contract.

The v3 wire protocol expects the initial page payload to be rendered as a
``<script data-page="app" type="application/json">`` element followed by an
empty ``<div id="app">`` mount point. Unit tests never exercise the Django
template rendering path, so these tests guard the part most likely to silently
break first-load rendering after the adapter upgrade.
"""

from http import HTTPStatus as status

import pytest
from django.urls import reverse


@pytest.mark.site
class TestInertiaTemplateContract:
    """Verify the Inertia layout renders the v3 first-load contract."""

    def test_first_load_renders_v3_script_tag(self, client):
        """The homepage first load must emit the v3 ``<script data-page>`` tag."""
        response = client.get(reverse("homepage"))
        assert response.status_code == status.OK
        body = response.content.decode()
        assert '<script data-page="app" type="application/json">' in body
        assert '<div id="app"></div>' in body

    def test_first_load_does_not_render_legacy_data_page_div(self, client):
        """The legacy ``<div id="app" data-page="...">`` contract must be gone."""
        response = client.get(reverse("homepage"))
        assert response.status_code == status.OK
        body = response.content.decode()
        assert 'id="app" data-page=' not in body

    def test_first_load_payload_is_valid_json(self, client):
        """The embedded page payload must be parseable JSON with the v3 shape."""
        import json
        import re

        response = client.get(reverse("homepage"))
        assert response.status_code == status.OK
        body = response.content.decode()
        match = re.search(
            r'<script data-page="app" type="application/json">(.*?)</script>',
            body,
            re.DOTALL,
        )
        assert match is not None, "v3 script tag not found in first-load response"
        page = json.loads(match.group(1))
        assert set(page.keys()) >= {"component", "props", "url", "version"}
