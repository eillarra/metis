"""Tests for the data migrations that clean up stored responses."""

from importlib import import_module

import pytest
from django.apps import apps as django_apps
from django.contrib.contenttypes.models import ContentType

from metis.models import InfoSheet, Place
from tests._factories import PlaceFactory
from tests._factories.rel import FormResponseFactory


@pytest.mark.django_db
def test_remove_n8_values():
    """Test that the values of the removed N8 option are dropped from stored responses."""
    migration = import_module("metis.migrations.0087_remove_n8_values")
    place = PlaceFactory()
    info_sheet = InfoSheet.objects.create(
        content_type=ContentType.objects.get_for_model(Place),
        object_id=place.id,
        data={"uurroster": ["maandag_VM", "donderdag_N8"], "voorkennis": "iets"},
    )
    form_response = FormResponseFactory(
        data={"uurroster": ["dinsdag_N8", "dinsdag_VM"], "klinische_activiteiten": ["oaes"]}
    )
    untouched = FormResponseFactory(data={"uurroster": ["woensdag_NM"], "klinische_activiteiten": ["aep"]})
    not_a_dict = FormResponseFactory(data=["not", "a", "dict"])

    migration.remove_n8_values(django_apps, None)
    migration.remove_n8_values(django_apps, None)

    info_sheet.refresh_from_db()
    form_response.refresh_from_db()
    untouched.refresh_from_db()
    not_a_dict.refresh_from_db()
    assert info_sheet.data == {"uurroster": ["maandag_VM"], "voorkennis": "iets"}
    assert form_response.data == {"uurroster": ["dinsdag_VM"], "klinische_activiteiten": ["oaes"]}
    assert untouched.data == {"uurroster": ["woensdag_NM"], "klinische_activiteiten": ["aep"]}
    assert not_a_dict.data == ["not", "a", "dict"]
