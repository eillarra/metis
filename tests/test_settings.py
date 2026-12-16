"""Guards for settings whose value depends on how they are merged across environments."""

import importlib
import os
import subprocess
import sys
from collections.abc import Callable
from types import ModuleType
from typing import TYPE_CHECKING, Any

import pytest
import sentry_sdk
from django.core.exceptions import ImproperlyConfigured
from django.template import EngineHandler
from rest_framework.settings import api_settings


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


def _noop_init(*_args: Any, **_kwargs: Any) -> None:
    """Swallow ``sentry_sdk.init`` calls while importing settings."""


def _import_production(
    monkeypatch: pytest.MonkeyPatch,
    init: Callable[..., None] = _noop_init,
    **env: str | None,
) -> ModuleType:
    """Imports production settings with a clean environment and no Sentry client.

    :param monkeypatch: pytest monkeypatch fixture.
    :param init: replacement for ``sentry_sdk.init``; a no-op by default.
    :param env: environment overrides; None removes the variable.
    :returns: The freshly imported production settings module.
    """
    monkeypatch.setattr(sentry_sdk, "init", init)
    monkeypatch.setenv("DJANGO_SECRET_KEY", "test")
    monkeypatch.setenv("DJANGO_ENCRYPTION_KEY", "test")
    monkeypatch.setenv("REDIS_URL", "redis://redis.example:6379")
    monkeypatch.delenv("REDIS_CACHE_DB", raising=False)
    monkeypatch.delenv("REDIS_HUEY_DB", raising=False)
    monkeypatch.delenv("DJANGO_ALLOWED_HOST", raising=False)
    monkeypatch.delenv("NOMAD_IP_http", raising=False)
    monkeypatch.delenv("SENTRY_DJANGO_DSN", raising=False)
    monkeypatch.delenv("SENTRY_VUE_DSN", raising=False)
    for key, value in env.items():
        if value is None:
            monkeypatch.delenv(key, raising=False)
        else:
            monkeypatch.setenv(key, value)

    module_name = "metis.settings.production"
    sys.modules.pop(module_name, None)
    try:
        return importlib.import_module(module_name)
    finally:
        sys.modules.pop(module_name, None)


@pytest.mark.unit
def test_production_sentry_init_options_are_supported(monkeypatch: pytest.MonkeyPatch) -> None:
    """The production Sentry config must only use options SDK 3 still accepts.

    The Docker build imports production settings for real, so an option removed
    by an SDK upgrade (``enable_logs``, ``sentry_logs_level``,
    ``send_default_pii``) breaks the image build while the mocked tests stay
    green. ``_get_options`` is the SDK's own validator; it also resolves the
    ``data_collection`` defaults, so the assertions cover the privacy policy:
    unknown nested keys are ignored by the SDK and would silently fall back to
    the permissive defaults.

    :param monkeypatch: pytest monkeypatch fixture.
    """
    resolved: dict[str, Any] = {}

    def recording_init(*args: Any, **kwargs: Any) -> None:
        resolved.update(sentry_sdk.client._get_options(*args, **kwargs))

    _import_production(monkeypatch, init=recording_init)
    data_collection = resolved["data_collection"]

    assert data_collection["user_info"] is False
    assert data_collection["http_bodies"] == []
    assert data_collection["queues"] is False
    assert data_collection["database_query_data"] is False
    assert data_collection["stack_frame_variables"] is False
    assert data_collection["cookies"] == {"mode": "off"}
    assert data_collection["url_query_params"] == {"mode": "off"}
    assert data_collection["http_headers"]["request"]["mode"] == "denylist"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("env", "expected"),
    [
        ({}, ("metis.ugent.be",)),
        ({"DJANGO_ALLOWED_HOST": "metistst.ugent.be"}, ("metistst.ugent.be",)),
        (
            {"DJANGO_ALLOWED_HOST": "metistst.ugent.be", "NOMAD_IP_http": "127.0.0.1"},
            ("metistst.ugent.be", "127.0.0.1"),
        ),
    ],
)
def test_production_allowed_hosts(
    monkeypatch: pytest.MonkeyPatch, env: dict[str, str | None], expected: tuple[str, ...]
) -> None:
    """The site hostname comes from the environment and Nomad's alloc IP is added.

    :param monkeypatch: pytest monkeypatch fixture.
    :param env: environment overrides for the import.
    :param expected: expected ``ALLOWED_HOSTS``.
    """
    production = _import_production(monkeypatch, **env)

    assert expected == production.ALLOWED_HOSTS


@pytest.mark.unit
@pytest.mark.parametrize("value", ["https://metistst.ugent.be", "metistst.ugent.be/path"])
def test_production_rejects_a_url_as_allowed_host(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    """``DJANGO_ALLOWED_HOST`` is a hostname, not a URL.

    :param monkeypatch: pytest monkeypatch fixture.
    :param value: invalid value for the setting.
    """
    with pytest.raises(ImproperlyConfigured, match="bare hostname"):
        _import_production(monkeypatch, DJANGO_ALLOWED_HOST=value)


@pytest.mark.unit
@pytest.mark.parametrize("key", ["DJANGO_SECRET_KEY", "DJANGO_ENCRYPTION_KEY"])
def test_production_requires_deployment_secrets(monkeypatch: pytest.MonkeyPatch, key: str) -> None:
    """A missing key fails at import instead of falling back to the literal default.

    :param monkeypatch: pytest monkeypatch fixture.
    :param key: secret whose removal must fail the import.
    """
    with pytest.raises(ImproperlyConfigured, match=key):
        _import_production(monkeypatch, **{key: None})


@pytest.mark.unit
@pytest.mark.parametrize(
    ("env", "expected_cache", "expected_huey"),
    [
        ({}, "redis://redis.example:6379/0", "redis://redis.example:6379/10"),
        (
            {"REDIS_CACHE_DB": "20", "REDIS_HUEY_DB": "21"},
            "redis://redis.example:6379/20",
            "redis://redis.example:6379/21",
        ),
        (
            {"REDIS_URL": "redis://redis.example:6379/"},
            "redis://redis.example:6379/0",
            "redis://redis.example:6379/10",
        ),
        ({"REDIS_URL": None}, "redis://localhost:6379/0", "redis://localhost:6379/10"),
    ],
)
def test_redis_databases_are_configurable(
    monkeypatch: pytest.MonkeyPatch,
    env: dict[str, str | None],
    expected_cache: str,
    expected_huey: str,
) -> None:
    """The cache and huey logical DBs come from env vars, with the standalone defaults.

    :param monkeypatch: pytest monkeypatch fixture.
    :param env: environment overrides for the import.
    :param expected_cache: expected cache URL.
    :param expected_huey: expected huey URL.
    """
    production = _import_production(monkeypatch, **env)

    assert production.CACHES["default"]["LOCATION"] == expected_cache
    assert production.CACHES["default"]["KEY_PREFIX"] == "metis"
    assert production.HUEY["connection"]["url"] == expected_huey


@pytest.mark.unit
@pytest.mark.parametrize(
    ("env", "message"),
    [
        ({"REDIS_CACHE_DB": "abc"}, "must be a non-negative integer"),
        ({"REDIS_CACHE_DB": "²"}, "must be a non-negative integer"),
        ({"REDIS_HUEY_DB": "-1"}, "must be a non-negative integer"),
        ({"REDIS_CACHE_DB": "2", "REDIS_HUEY_DB": "2"}, "must differ"),
        ({"REDIS_URL": "redis://redis.example:6379/5"}, "must not include a database path"),
        ({"REDIS_URL": "http://redis.example:6379"}, "must be a redis:// or rediss:// URL"),
        ({"REDIS_URL": ""}, "must be a redis:// or rediss:// URL"),
    ],
)
def test_redis_settings_reject_invalid_config(
    monkeypatch: pytest.MonkeyPatch, env: dict[str, str | None], message: str
) -> None:
    """A misconfigured shared Valkey fails at import instead of landing in another app's DB.

    :param monkeypatch: pytest monkeypatch fixture.
    :param env: environment overrides for the import.
    :param message: expected part of the error message.
    """
    with pytest.raises(ImproperlyConfigured, match=message):
        _import_production(monkeypatch, **env)


@pytest.mark.unit
def test_compress_uses_the_in_process_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    """``compress`` runs during the image build, where no Redis is reachable.

    :param monkeypatch: pytest monkeypatch fixture.
    """
    production = _import_production(monkeypatch)

    assert production.COMPRESS_CACHE_BACKEND == "staticfiles"
    assert production.CACHES["staticfiles"]["BACKEND"].endswith("LocMemCache")


@pytest.mark.unit
def test_test_settings_do_not_inherit_development() -> None:
    """Loading ``metis.settings.test`` must not run development settings first.

    The package ``__init__`` used to import development for every non-production
    environment, mutating shared dicts (``REST_FRAMEWORK``) before ``test.py``
    imported ``base``.
    """
    assert "metis.api.renderers.NoFormBrowsableAPIRenderer" not in api_settings.DEFAULT_RENDERER_CLASSES


@pytest.mark.unit
def test_tst_env_loads_production_settings() -> None:
    """``DJANGO_ENV=tst`` routes the settings package to production."""
    env = {
        **os.environ,
        "DJANGO_ENV": "tst",
        "DJANGO_SETTINGS_MODULE": "metis.settings",
        "DJANGO_SECRET_KEY": "test",
        "DJANGO_ENCRYPTION_KEY": "test",
        "DATABASE_URL": "mysql://build@localhost/build",
        "SPARTA_DATABASE_URL": "mysql://build@localhost/build",
    }
    result = subprocess.run(
        [sys.executable, "-c", "import metis.settings as s; print(s.DEBUG, s.ENV)"],
        capture_output=True,
        text=True,
        check=True,
        env=env,
    )

    assert result.stdout.split() == ["False", "tst"]
