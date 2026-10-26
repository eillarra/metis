/**
 * Helpers for the umbrella (parent) place of a place.
 */

interface PlaceMemberOption {
  label: string;
  value: number;
}

/**
 * The places that may become a member place of an umbrella place.
 *
 * Only places of the same education that are not an umbrella themselves, have no
 * umbrella and no member places of their own qualify, and the umbrella cannot become
 * a member place of itself.
 *
 * @param places - The places of the education.
 * @param umbrellaId - The id of the umbrella place.
 * @param memberIds - The ids of the places that already belong to the umbrella.
 * @returns The selectable member places.
 */
function get_member_place_options(places: Place[], umbrellaId: number, memberIds: number[]): PlaceMemberOption[] {
  const members = new Set(memberIds);

  return places
    .filter((place) => place.id !== umbrellaId)
    .filter((place) => !place.is_umbrella)
    .filter((place) => !place.parent)
    .filter((place) => !(place.children || []).length)
    .filter((place) => !members.has(place.id))
    .map((place) => ({
      label: `${place.name} (${place.code})`,
      value: place.id,
    }));
}

/**
 * Apply a member-place change to the places of an education.
 *
 * The umbrella place gets the new member list; every linked or unlinked place gets
 * its umbrella (or none) and the matching umbrella name.
 *
 * @param places - The places of the education.
 * @param umbrella - The umbrella place.
 * @param children - The member places as returned by the API.
 * @param changes - The place ids that were added and removed.
 * @returns The updated places.
 */
function apply_umbrella_members(
  places: Place[],
  umbrella: Place,
  children: PlaceChild[],
  changes: UmbrellaMemberChanges,
): Place[] {
  const memberIds = new Set(children.map((child) => child.id));
  const changedIds = new Set([...changes.add, ...changes.remove]);

  return places.map((place) => {
    if (place.id === umbrella.id) {
      return { ...place, children };
    }
    if (!changedIds.has(place.id)) {
      return place;
    }

    const parent = memberIds.has(place.id) ? umbrella.id : null;
    return { ...place, parent, parent_name: parent ? umbrella.name : null };
  });
}

export { apply_umbrella_members, get_member_place_options };
export type { PlaceMemberOption };
