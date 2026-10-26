"""Tests for the geneeskunde SPARTA sync tasks."""

from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from metis.models import Internship
from metis.tasks.custom.geneeskunde import sync_huisartsen_internships_with_sparta
from tests._factories import AdminFactory


@pytest.fixture(autouse=True)
def metis_bot(db):
    """Return the bot user the sync works as."""
    return AdminFactory()


def run_internships_sync(student_map: dict, sparta_internships: list) -> int:
    """Run the internships sync for the given synced students and SPARTA internships. Returns the new internships."""
    internships_before = Internship.objects.count()

    with (
        patch("metis.tasks.custom.geneeskunde.sync_students", return_value=student_map),
        patch("metis.tasks.custom.geneeskunde.Lacedeamon") as lacedeamon,
    ):
        lacedeamon.return_value.get_internships.return_value.filter.return_value = sparta_internships
        sync_huisartsen_internships_with_sparta.call_local()

        # a skip only means something if the task did read the internships
        lacedeamon.return_value.get_internships.return_value.filter.assert_called()

    return Internship.objects.count() - internships_before


def test_sync_internships_skips_students_that_were_not_synced():
    """The internships of a student that could not be synced are skipped, instead of failing the whole run."""
    sparta_internship = SimpleNamespace(id=1, student_id=404, start_date=date(2026, 1, 5), end_date=date(2026, 1, 30))

    assert run_internships_sync({}, [sparta_internship]) == 0


def test_sync_internships_skips_internships_without_dates():
    """SPARTA internships without dates are skipped, instead of failing the whole run."""
    sparta_internship = SimpleNamespace(id=1, student_id=1, start_date=None, end_date=None)

    assert run_internships_sync({1: 1}, [sparta_internship]) == 0
