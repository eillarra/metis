import pytest
from django.core.exceptions import ValidationError

from metis.utils.factories import EducationFactory


@pytest.mark.django_db
def test_invalid_config():  # noqa: D103
    with pytest.raises(ValidationError):
        education = EducationFactory(config={})
        education.clean()
