from unittest.mock import patch

import pytest
from django.db import IntegrityError, transaction

from metis.models.rel.phone_numbers import PhoneNumber
from metis.models.rel.signatures import Signature


def test_non_editable_mixin(db, t_project, t_office_member):
    """Test NonEditableMixin via Signature."""
    signature = Signature(content_object=t_project, user=t_office_member, signed_text="text")
    signature.save()

    with pytest.raises(ValueError):
        signature.signed_text = "text2"
        signature.save()


def test_create_or_pass_ignores_duplicates_and_keeps_transaction_usable(db, t_project):
    """A duplicate insert returns None, and a surrounding transaction stays usable."""
    kwargs = {"content_object": t_project, "number": "+32 987 65 43 21", "type": PhoneNumber.MOBILE}
    phone_numbers = PhoneNumber.objects.count()

    with transaction.atomic():
        assert PhoneNumber.objects.create_or_pass(**kwargs) is not None
        assert PhoneNumber.objects.create_or_pass(**kwargs) is None
        assert PhoneNumber.objects.count() == phone_numbers + 1  # the transaction still accepts queries


@pytest.mark.parametrize(
    "changes", [{"number": "+32987654321"}, {"type": PhoneNumber.LANDLINE}], ids=["number-written-differently", "type"]
)
def test_create_or_pass_ignores_what_has_the_same_unique_key(db, t_project, changes):
    """The key is the content object and the stored (formatted) number: the type is not part of it."""
    kwargs = {"content_object": t_project, "number": "+32 987 65 43 21", "type": PhoneNumber.MOBILE}
    phone_numbers = PhoneNumber.objects.count()
    assert PhoneNumber.objects.create_or_pass(**kwargs) is not None

    assert PhoneNumber.objects.create_or_pass(**(kwargs | changes)) is None
    assert PhoneNumber.objects.count() == phone_numbers + 1


def test_create_or_pass_raises_what_is_not_a_duplicate(db, t_project):
    """Only a duplicate is passed over: any other failed insert is an error, and the transaction stays usable."""
    phone_numbers = PhoneNumber.objects.count()

    with transaction.atomic():
        with pytest.raises(IntegrityError, match=r"\btype\b"):
            PhoneNumber.objects.create_or_pass(content_object=t_project, number="+32 987 65 43 21", type=None)

        assert PhoneNumber.objects.count() == phone_numbers  # the transaction still accepts queries


def test_create_or_pass_through_a_related_manager(db, t_office_member):
    """The relation of a related manager (`user.phone_numbers`) is set, as with `create()`."""
    kwargs = {"number": "+32 987 65 43 21", "type": PhoneNumber.MOBILE}

    phone_number = t_office_member.phone_numbers.create_or_pass(**kwargs)

    assert phone_number is not None
    assert phone_number.content_object == t_office_member
    assert t_office_member.phone_numbers.create_or_pass(**kwargs) is None


def test_create_or_pass_ignores_the_duplicate_error_of_mysql(db):
    """MySQL (production) reports a duplicate with its error code: the suite runs on SQLite, which never says so."""
    error = IntegrityError(1062, "Duplicate entry '1-2-+32 9 876 54 321' for key 'metis_rel_phone_number.x'")

    with patch.object(PhoneNumber.objects, "create", side_effect=error):
        assert PhoneNumber.objects.create_or_pass(number="+32 987 65 43 21", type=PhoneNumber.MOBILE) is None


@pytest.mark.parametrize(
    "error",
    [
        IntegrityError(1048, "Column 'type' cannot be null"),
        IntegrityError(1452, "Cannot add or update a child row: a foreign key constraint fails"),
    ],
    ids=["not-null", "foreign-key"],
)
def test_create_or_pass_raises_the_other_errors_of_mysql(db, error):
    """The other integrity errors of MySQL are raised, whatever their message says."""
    with patch.object(PhoneNumber.objects, "create", side_effect=error), pytest.raises(IntegrityError) as raised:
        PhoneNumber.objects.create_or_pass(number="+32 987 65 43 21", type=PhoneNumber.MOBILE)

    assert raised.value is error
