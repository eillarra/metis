"""Tests for the request validation helpers shared by the API views."""

import pytest
from rest_framework.exceptions import ValidationError

from metis.api.views.base import get_validated_id, get_validated_phone_number, invalid_request


@pytest.mark.unit
def test_invalid_request_has_the_standard_error_shape():
    """The error is a 400 with a single `detail` message."""
    error = invalid_request("Something is wrong")

    assert error.status_code == 400
    assert error.detail == {"detail": "Something is wrong"}


@pytest.mark.unit
@pytest.mark.parametrize("value", [None, ""])
def test_get_validated_id_is_none_when_not_given(value):
    """An empty value is no id."""
    assert get_validated_id(value) is None


@pytest.mark.unit
@pytest.mark.parametrize(("value", "expected"), [(12, 12), ("12", 12), ("007", 7)])
def test_get_validated_id_accepts_whole_numbers(value, expected):
    """Whole numbers are ids, written as numbers or as text."""
    assert get_validated_id(value) == expected


@pytest.mark.unit
@pytest.mark.parametrize(
    "value",
    [
        "abc",
        "1.5",
        1.5,
        "-1",
        -1,
        " 1",
        "1 ",
        True,
        False,
        [1],
        {"id": 1},  # not a whole number
        0,
        "0",
        "000",  # no id is 0
        "²",
        "①",
        "١٢",  # digits that are not 0-9
        pytest.param("9" * 5000, id="5000-digits"),  # more digits than int() is willing to read
    ],
)
def test_get_validated_id_refuses_everything_else(value):
    """Anything else is a 400 that names the value."""
    with pytest.raises(ValidationError) as raised:
        get_validated_id(value)

    assert raised.value.status_code == 400
    assert raised.value.detail == {"detail": f"Invalid id: {value!r}."}


@pytest.mark.unit
@pytest.mark.parametrize("number", [None, ""])
def test_get_validated_phone_number_is_none_when_not_given(number):
    """An empty value is no phone number."""
    assert get_validated_phone_number(number) is None


@pytest.mark.unit
@pytest.mark.parametrize("number", ["0498 12 34 56", "+32 987654321"])
def test_get_validated_phone_number_returns_the_number_as_given(number):
    """A phone number that can be read is returned as it was written: it is formatted when it is stored."""
    assert get_validated_phone_number(number) == number


@pytest.mark.unit
@pytest.mark.parametrize("number", ["not a number", 12345, ["+32 987654321"], 0, False, [], {}])
def test_get_validated_phone_number_refuses_invalid_numbers(number):
    """Text that is no phone number, and values that are not text, are a 400."""
    with pytest.raises(ValidationError) as raised:
        get_validated_phone_number(number)

    assert raised.value.status_code == 400
    assert raised.value.detail == {"detail": "Invalid phone number"}
