import pytest

from metis.models import File
from metis.utils.factories import PlaceFactory


@pytest.fixture
def uz():
    """Create a place for UZ."""
    return PlaceFactory(code="UZ")


@pytest.mark.django_db
def test_add_multiple_files_without_code(uz):
    """An object can have multiple NULL codes."""
    File.objects.create(content_object=uz, description="file1")
    File.objects.create(content_object=uz, description="file2")
    assert uz.files.count() == 2


@pytest.mark.django_db
def test_add_file_with_tags(uz):
    """An object can have files with different tags."""
    File.objects.create(content_object=uz, description="file1")
    File.objects.create(content_object=uz, description="file2")
    File.objects.create(content_object=uz, tags=["_type:agreement"], description="agreement1")
    assert uz.files.count() == 3


@pytest.mark.django_db
def test_file_category_from_tags(uz):
    """Files can be categorized using _type: tags."""
    file1 = File.objects.create(content_object=uz, description="file1")
    assert file1._get_file_category() is None

    file2 = File.objects.create(content_object=uz, tags=["_type:agreement"], description="agreement1")
    assert file2._get_file_category() == "agreement"

    file3 = File.objects.create(content_object=uz, tags=["_visible:place", "_type:contract"], description="contract1")
    assert file3._get_file_category() == "contract"
