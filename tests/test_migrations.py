"""Guards against migrations importing code that is not shipped in the image."""

import re
from pathlib import Path

import pytest


_MIGRATIONS = Path(__file__).resolve().parents[1] / "metis" / "migrations"
_TEST_IMPORT = re.compile(r"^\s*(?:from|import)\s+tests\b", re.MULTILINE)


@pytest.mark.unit
def test_migrations_do_not_import_the_test_package() -> None:
    """The production image excludes ``tests`` but Django imports every migration.

    A module-level import from ``tests`` breaks ``manage.py migrate`` before any
    migration runs.
    """
    offenders = [path.name for path in _MIGRATIONS.glob("*.py") if _TEST_IMPORT.search(path.read_text())]

    assert offenders == []
