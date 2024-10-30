import pytest

from metis.models.rel.signatures import Signature


def test_non_editable_mixin(db, t_project, t_office_member):
    """Test NonEditableMixin via Signature."""
    signature = Signature(content_object=t_project, user=t_office_member, signed_text="text")
    signature.save()

    with pytest.raises(ValueError):
        signature.signed_text = "text2"
        signature.save()
