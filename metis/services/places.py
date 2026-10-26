"""Service to link and unlink the member places of an umbrella place."""

from typing import TYPE_CHECKING

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework.exceptions import ValidationError as ApiValidationError

from metis.models.places import Place


if TYPE_CHECKING:
    from metis.models.users import User


def _refuse(message: str) -> ApiValidationError:
    """Build a 400 error in the API's ``{"detail": "..."}`` shape.

    :param message: The message shown to the user.
    :returns: The validation error.
    """
    return ApiValidationError({"detail": message})


def set_member_places(umbrella: Place, add_ids: list[int], remove_ids: list[int], *, by: User) -> None:
    """Link and unlink the member places of an umbrella place in one transaction.

    The one-level umbrella rules apply: an umbrella place and a place that is already
    a member place or has member places of its own cannot join. A failure on one place
    leaves every place as it was.

    :param umbrella: The umbrella place.
    :param add_ids: The ids of the places to link.
    :param remove_ids: The ids of the places to unlink.
    :param by: The office member making the change.
    :raises ApiValidationError: If the umbrella or one of the places cannot change.
    """
    if not umbrella.is_umbrella:
        raise _refuse("Only an umbrella place can have member places.")

    if set(add_ids) & set(remove_ids):
        raise _refuse("A place cannot be added and removed in the same save.")

    with transaction.atomic():
        places = {
            place.id: place
            for place in Place.objects.select_for_update().filter(
                id__in=add_ids + remove_ids, education=umbrella.education
            )
        }

        for place_id in add_ids:
            _add_member_place(umbrella, places.get(place_id), place_id, by)

        for place_id in remove_ids:
            _remove_member_place(umbrella, places.get(place_id), place_id, by)


def _add_member_place(umbrella: Place, place: Place | None, place_id: int, by: User) -> None:
    """Make a place a member place of the umbrella place.

    :param umbrella: The umbrella place.
    :param place: The place to link, when it belongs to the umbrella's education.
    :param place_id: The id of the place to link.
    :param by: The office member making the change.
    :raises ApiValidationError: If the place cannot become a member place.
    """
    if place is None:
        raise _refuse(f"Place {place_id} does not belong to this education.")
    if place.is_umbrella:
        raise _refuse(f"{place.name} is an umbrella place and cannot become a member place.")
    if place.parent_id:
        raise _refuse(f"{place.name} already belongs to an umbrella place.")
    if place.children.exists():
        raise _refuse(f"{place.name} has member places and cannot become a member place.")

    place.parent = umbrella
    place.updated_by = by
    try:
        place.clean()
    except DjangoValidationError as exc:
        raise _refuse(f"{place.name}: {' '.join(exc.messages)}") from exc
    place.save()


def _remove_member_place(umbrella: Place, place: Place | None, place_id: int, by: User) -> None:
    """Unlink a member place from the umbrella place.

    :param umbrella: The umbrella place.
    :param place: The place to unlink, when it belongs to the umbrella's education.
    :param place_id: The id of the place to unlink.
    :param by: The office member making the change.
    :raises ApiValidationError: If the place is no member place of the umbrella place.
    """
    if place is None or place.parent_id != umbrella.id:
        raise _refuse(f"Place {place_id} is not a member place of this umbrella place.")

    place.parent = None
    place.updated_by = by
    place.save()
