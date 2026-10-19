import pytest
from django.db import transaction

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
