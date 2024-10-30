import pytest

from metis.models.validators import ValidationError, validate_list_of_integers, validate_list_of_strings


@pytest.mark.parametrize(
    "valid",
    [
        (["a", "b", "c"]),
        (["1", "2", "3"]),
        (["1", "2", "3", "4", "5"]),
        (["a", "b", "c", "d", "e"]),
        (["a", "b", "c", "1", "2"]),
        (["1", "2", "3", "a", "b"]),
    ],
)
def test_validate_list_of_strings(valid):  # noqa: D103
    validate_list_of_strings(valid)


@pytest.mark.parametrize(
    "invalid",
    [
        ("a",),
        (["a", "b", 1]),
        (["1", "2", 3]),
        (["1", "2", "3", 4, 5]),
        (["a", "b", "c", "d", 5]),
        (["a", "b", "c", 1, 2]),
        (["1", "2", "3", "a", "b", 4]),
    ],
)
def test_validate_list_of_strings_raises(invalid):  # noqa: D103
    with pytest.raises(ValidationError):
        validate_list_of_strings(invalid)


@pytest.mark.parametrize(
    "valid",
    [
        ([1, 2, 3]),
        ([1, 2, 3, 4, 5]),
        ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]),
        ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]),
    ],
)
def test_validate_list_of_integers(valid):  # noqa: D103
    validate_list_of_integers(valid)
