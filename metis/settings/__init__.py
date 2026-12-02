# flake8: noqa

import os

from django.core.exceptions import ImproperlyConfigured

_settings_module = os.environ.get("DJANGO_SETTINGS_MODULE", "metis.settings")

if _settings_module == "metis.settings":
    env = os.environ.get("DJANGO_ENV", "development")
    if env in {"production", "tst", "staging"}:
        # `tst` is the Nomad test cluster; `staging` is kept as a legacy alias.
        from .production import *  # noqa: F401, F403
    elif env == "development":
        from .development import *  # noqa: F401, F403
    else:
        raise ImproperlyConfigured(f"Unknown DJANGO_ENV {env!r}.")
