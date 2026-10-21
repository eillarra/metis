"""Tests for the email address helpers."""

import pytest

from metis.utils.emails import split_mailbox, validate_email_address


@pytest.mark.unit
def test_validate_email_address_refuses_an_address_too_long_to_store():
    """An address that the validator accepts, but no email field can hold, is invalid."""
    longest = f"{'a' * 64}@{'b' * 63}.{'c' * 63}.{'d' * 53}.example"
    assert len(longest) == 254
    assert validate_email_address(longest) == longest

    with pytest.raises(ValueError, match="longer than 254 characters"):
        validate_email_address(f"e{longest}")


@pytest.mark.unit
@pytest.mark.parametrize(
    "email",
    ["info@praktijk.example", "Info@Praktijk.example", "info+stage@praktijk.example", "info++tom@praktijk.example"],
)
def test_split_mailbox(email):
    """An address, a `+tag` and an alias of it are delivered to the same mailbox."""
    assert split_mailbox(email) == ("info", "praktijk.example")


@pytest.mark.unit
@pytest.mark.parametrize("email", ["++tom@praktijk.example", "+stage@praktijk.example", "info@", "info"])
def test_split_mailbox_refuses_an_address_without_mailbox(email):
    """An address without a local part before its `+`, or without domain, has no mailbox."""
    with pytest.raises(ValueError, match="Invalid email address"):
        split_mailbox(email)
