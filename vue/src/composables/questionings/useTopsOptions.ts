import { computed, type ComputedRef, type Ref } from 'vue';

interface TopsOption extends ProjectPlaceOption {
  disable: boolean;
  selected: boolean;
  disciplineDisabled: boolean;
  locationDisabled: boolean;
  locationsLimitReached: boolean;
}

interface TopsOptionsResult {
  options: ComputedRef<TopsOption[]>;
  locationsMap: ComputedRef<Record<PlaceLocation['code'], PlaceLocation>>;
  locationsConstraints: TopsLocationsConstraint[];
}

/**
 * Composable for computing TOPS form options with constraint checking.
 *
 * Handles location constraints (max selections per location group) and
 * discipline/place skip lists.
 *
 * @param projectPlaces - List of available project places.
 * @param selectedIds - Currently selected project place IDs.
 * @param definition - TOPS form definition with constraints.
 * @param skipPlaceIds - Place IDs to skip (previously selected elsewhere).
 * @param skipDisciplineIds - Discipline IDs to skip.
 * @returns Options with computed disable states and constraint maps.
 */
export function useTopsOptions(
  projectPlaces: ComputedRef<ProjectPlace[]> | Ref<ProjectPlace[]>,
  selectedIds: ComputedRef<number[]> | Ref<number[]>,
  definition: ComputedRef<TopsFormDefinition> | Ref<TopsFormDefinition>,
  skipPlaceIds: ComputedRef<number[]> | Ref<number[]>,
  skipDisciplineIds: ComputedRef<number[] | null> | Ref<number[] | null>,
): TopsOptionsResult {
  const disciplineCount = computed<number>(() => {
    const disciplines: number[] = [];
    projectPlaces.value.forEach((projectPlace) => {
      if (projectPlace.Disciplines) {
        disciplines.push(...projectPlace.Disciplines.map((discipline) => discipline.id));
      }
    });
    return new Set(disciplines).size;
  });

  const placeLocationMap = computed<Record<number, PlaceLocation>>(() => {
    return projectPlaces.value.reduce(
      (acc, projectPlace) => {
        if (projectPlace.Place?.Location) {
          acc[projectPlace.Place.id] = projectPlace.Place.Location;
        }
        return acc;
      },
      {} as Record<number, PlaceLocation>,
    );
  });

  const locationsMap = computed<Record<PlaceLocation['code'], PlaceLocation>>(() => {
    return projectPlaces.value.reduce(
      (acc, projectPlace) => {
        if (projectPlace.Place?.Location) {
          acc[projectPlace.Place.Location.code] = projectPlace.Place.Location;
        }
        return acc;
      },
      {} as Record<PlaceLocation['code'], PlaceLocation>,
    );
  });

  const locationsConstraints: TopsLocationsConstraint[] = (definition.value.constraints || []).filter(
    (constraint) => constraint.code === 'locations',
  ) as TopsLocationsConstraint[];

  const selectedProjectPlaces = computed<ProjectPlace[]>(() => {
    return projectPlaces.value.filter((projectPlace) => selectedIds.value.includes(projectPlace.id));
  });

  const projectPlaceOptions = computed<ProjectPlaceOption[]>(() => {
    return projectPlaces.value.map((projectPlace: ProjectPlace) => {
      const preCaption = projectPlace.Place?.Location ? projectPlace.Place.Location.name + ' / ' : '';
      const postCaption =
        disciplineCount.value > 1
          ? ' / ' + (projectPlace.Disciplines?.map((discipline) => discipline.name).join(' ') || '')
          : '';

      return {
        value: projectPlace.id,
        label: projectPlace.Place?.name || '',
        place_id: projectPlace.Place?.id || 0,
        caption: preCaption + (projectPlace.Place?.Type?.name || '') + postCaption,
        disciplines: projectPlace.Disciplines?.map((discipline) => discipline.name).join(' ') || '',
      };
    });
  });

  const options = computed<TopsOption[]>(() => {
    return projectPlaceOptions.value.map((option) => {
      const d = skipDisciplineIds.value || [];
      const disciplineDisabled =
        (d.length === 2 && d[0] === 1 && d[1] === 1 && option.caption === 'Klinisch') ||
        (d.length === 2 && d[0] === 2 && d[1] === 2 && option.caption === 'Prothetisch');
      const locationDisabled = skipPlaceIds.value.includes(option.place_id);
      const selected = selectedIds.value.includes(option.value);

      const locationsLimitReached = checkLocationsLimitReached(
        option.place_id,
        placeLocationMap.value,
        locationsConstraints,
        selectedProjectPlaces.value,
      );

      return {
        ...option,
        disable: selected || disciplineDisabled || locationDisabled || locationsLimitReached,
        selected,
        disciplineDisabled,
        locationDisabled,
        locationsLimitReached,
      };
    });
  });

  return {
    options,
    locationsMap,
    locationsConstraints,
  };
}

/**
 * Check if selecting a place would exceed location constraints.
 *
 * @param placeId - The place ID to check.
 * @param placeLocationMap - Map of place IDs to their locations.
 * @param constraints - Location constraints from the form definition.
 * @param selectedPlaces - Currently selected project places.
 * @returns True if the limit has been reached for this place's location group.
 */
export function checkLocationsLimitReached(
  placeId: number,
  placeLocationMap: Record<number, PlaceLocation>,
  constraints: TopsLocationsConstraint[],
  selectedPlaces: ProjectPlace[],
): boolean {
  if (!constraints || constraints.length === 0) {
    return false;
  }

  const placeLocation = placeLocationMap[placeId];
  if (!placeLocation) {
    return false;
  }

  return constraints.some((constraint) => {
    const placeInGroup = constraint.location_codes.includes(placeLocation.code);
    if (!placeInGroup) {
      return false;
    }

    const count = selectedPlaces.filter(
      (projectPlace) =>
        projectPlace.Place?.Location?.code && constraint.location_codes.includes(projectPlace.Place.Location.code),
    ).length;

    return count >= constraint.limit;
  });
}
