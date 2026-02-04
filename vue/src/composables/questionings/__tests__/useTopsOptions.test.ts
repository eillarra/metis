import { describe, it, expect } from 'vitest';
import { ref } from 'vue';

import { useTopsOptions, checkLocationsLimitReached } from '../useTopsOptions';

// Factory functions for test data
function createProjectPlace(overrides: Partial<ProjectPlace> = {}): ProjectPlace {
  return {
    id: 1,
    Place: {
      id: 1,
      name: 'Test Place',
      Location: { code: 'gent', name: 'Gent' },
      Type: { name: 'Hospital' },
    },
    Disciplines: [{ id: 1, name: 'General' }],
    ...overrides,
  } as ProjectPlace;
}

function createDefinition(overrides: Partial<TopsFormDefinition> = {}): TopsFormDefinition {
  return {
    type: 'project_places',
    num_tops: 5,
    constraints: [],
    require_motivation: false,
    ...overrides,
  } as TopsFormDefinition;
}

describe('checkLocationsLimitReached', () => {
  it('returns false when there are no constraints', () => {
    const result = checkLocationsLimitReached(1, { 1: { code: 'gent', name: 'Gent' } as PlaceLocation }, [], []);
    expect(result).toBe(false);
  });

  it('returns false when place is not in any constraint group', () => {
    const constraints: TopsLocationsConstraint[] = [{ code: 'locations', location_codes: ['antwerpen'], limit: 2 }];
    const result = checkLocationsLimitReached(
      1,
      { 1: { code: 'gent', name: 'Gent' } as PlaceLocation },
      constraints,
      [],
    );
    expect(result).toBe(false);
  });

  it('returns false when limit is not yet reached', () => {
    const constraints: TopsLocationsConstraint[] = [{ code: 'locations', location_codes: ['gent'], limit: 3 }];
    const selectedPlaces: ProjectPlace[] = [
      createProjectPlace({ id: 10, Place: { id: 10, Location: { code: 'gent', name: 'Gent' } } as Place }),
      createProjectPlace({ id: 11, Place: { id: 11, Location: { code: 'gent', name: 'Gent' } } as Place }),
    ];
    const result = checkLocationsLimitReached(
      1,
      { 1: { code: 'gent', name: 'Gent' } as PlaceLocation },
      constraints,
      selectedPlaces,
    );
    expect(result).toBe(false);
  });

  it('returns true when limit is exactly reached', () => {
    const constraints: TopsLocationsConstraint[] = [{ code: 'locations', location_codes: ['gent'], limit: 2 }];
    const selectedPlaces: ProjectPlace[] = [
      createProjectPlace({ id: 10, Place: { id: 10, Location: { code: 'gent', name: 'Gent' } } as Place }),
      createProjectPlace({ id: 11, Place: { id: 11, Location: { code: 'gent', name: 'Gent' } } as Place }),
    ];
    const result = checkLocationsLimitReached(
      1,
      { 1: { code: 'gent', name: 'Gent' } as PlaceLocation },
      constraints,
      selectedPlaces,
    );
    expect(result).toBe(true);
  });

  it('returns true when limit is exceeded', () => {
    const constraints: TopsLocationsConstraint[] = [{ code: 'locations', location_codes: ['gent'], limit: 1 }];
    const selectedPlaces: ProjectPlace[] = [
      createProjectPlace({ id: 10, Place: { id: 10, Location: { code: 'gent', name: 'Gent' } } as Place }),
      createProjectPlace({ id: 11, Place: { id: 11, Location: { code: 'gent', name: 'Gent' } } as Place }),
    ];
    const result = checkLocationsLimitReached(
      1,
      { 1: { code: 'gent', name: 'Gent' } as PlaceLocation },
      constraints,
      selectedPlaces,
    );
    expect(result).toBe(true);
  });

  it('handles multiple location codes in one constraint', () => {
    const constraints: TopsLocationsConstraint[] = [
      { code: 'locations', location_codes: ['gent', 'antwerpen'], limit: 3 },
    ];
    const selectedPlaces: ProjectPlace[] = [
      createProjectPlace({ id: 10, Place: { id: 10, Location: { code: 'gent', name: 'Gent' } } as Place }),
      createProjectPlace({ id: 11, Place: { id: 11, Location: { code: 'antwerpen', name: 'Antwerpen' } } as Place }),
      createProjectPlace({ id: 12, Place: { id: 12, Location: { code: 'gent', name: 'Gent' } } as Place }),
    ];
    const result = checkLocationsLimitReached(
      1,
      { 1: { code: 'gent', name: 'Gent' } as PlaceLocation },
      constraints,
      selectedPlaces,
    );
    expect(result).toBe(true);
  });
});

describe('useTopsOptions', () => {
  it('returns empty options when projectPlaces is empty', () => {
    const projectPlaces = ref<ProjectPlace[]>([]);
    const selectedIds = ref<number[]>([]);
    const definition = ref(createDefinition());
    const skipPlaceIds = ref<number[]>([]);
    const skipDisciplineIds = ref<number[] | null>(null);

    const { options } = useTopsOptions(projectPlaces, selectedIds, definition, skipPlaceIds, skipDisciplineIds);

    expect(options.value).toHaveLength(0);
  });

  it('creates options from project places', () => {
    const projectPlaces = ref<ProjectPlace[]>([
      createProjectPlace({
        id: 1,
        Place: { id: 1, name: 'Hospital A', Location: { code: 'gent', name: 'Gent' } } as Place,
      }),
      createProjectPlace({
        id: 2,
        Place: { id: 2, name: 'Hospital B', Location: { code: 'antwerpen', name: 'Antwerpen' } } as Place,
      }),
    ]);
    const selectedIds = ref<number[]>([]);
    const definition = ref(createDefinition());
    const skipPlaceIds = ref<number[]>([]);
    const skipDisciplineIds = ref<number[] | null>(null);

    const { options } = useTopsOptions(projectPlaces, selectedIds, definition, skipPlaceIds, skipDisciplineIds);

    expect(options.value).toHaveLength(2);
    expect(options.value[0].label).toBe('Hospital A');
    expect(options.value[1].label).toBe('Hospital B');
  });

  it('marks selected options as disabled', () => {
    const projectPlaces = ref<ProjectPlace[]>([
      createProjectPlace({
        id: 1,
        Place: { id: 1, name: 'Hospital A', Location: { code: 'gent', name: 'Gent' } } as Place,
      }),
      createProjectPlace({
        id: 2,
        Place: { id: 2, name: 'Hospital B', Location: { code: 'antwerpen', name: 'Antwerpen' } } as Place,
      }),
    ]);
    const selectedIds = ref<number[]>([1]);
    const definition = ref(createDefinition());
    const skipPlaceIds = ref<number[]>([]);
    const skipDisciplineIds = ref<number[] | null>(null);

    const { options } = useTopsOptions(projectPlaces, selectedIds, definition, skipPlaceIds, skipDisciplineIds);

    expect(options.value[0].selected).toBe(true);
    expect(options.value[0].disable).toBe(true);
    expect(options.value[1].selected).toBe(false);
    expect(options.value[1].disable).toBe(false);
  });

  it('marks skipPlaceIds as location disabled', () => {
    const projectPlaces = ref<ProjectPlace[]>([
      createProjectPlace({
        id: 1,
        Place: { id: 10, name: 'Hospital A', Location: { code: 'gent', name: 'Gent' } } as Place,
      }),
      createProjectPlace({
        id: 2,
        Place: { id: 20, name: 'Hospital B', Location: { code: 'antwerpen', name: 'Antwerpen' } } as Place,
      }),
    ]);
    const selectedIds = ref<number[]>([]);
    const definition = ref(createDefinition());
    const skipPlaceIds = ref<number[]>([10]);
    const skipDisciplineIds = ref<number[] | null>(null);

    const { options } = useTopsOptions(projectPlaces, selectedIds, definition, skipPlaceIds, skipDisciplineIds);

    expect(options.value[0].locationDisabled).toBe(true);
    expect(options.value[0].disable).toBe(true);
    expect(options.value[1].locationDisabled).toBe(false);
    expect(options.value[1].disable).toBe(false);
  });

  it('applies location constraints correctly', () => {
    const projectPlaces = ref<ProjectPlace[]>([
      createProjectPlace({
        id: 1,
        Place: { id: 1, name: 'Gent Hospital 1', Location: { code: 'gent', name: 'Gent' } } as Place,
      }),
      createProjectPlace({
        id: 2,
        Place: { id: 2, name: 'Gent Hospital 2', Location: { code: 'gent', name: 'Gent' } } as Place,
      }),
      createProjectPlace({
        id: 3,
        Place: { id: 3, name: 'Gent Hospital 3', Location: { code: 'gent', name: 'Gent' } } as Place,
      }),
      createProjectPlace({
        id: 4,
        Place: { id: 4, name: 'Antwerpen Hospital', Location: { code: 'antwerpen', name: 'Antwerpen' } } as Place,
      }),
    ]);
    // User has already selected 2 Gent places
    const selectedIds = ref<number[]>([1, 2]);
    const definition = ref(
      createDefinition({
        constraints: [{ code: 'locations', location_codes: ['gent'], limit: 2 } as TopsLocationsConstraint],
      }),
    );
    const skipPlaceIds = ref<number[]>([]);
    const skipDisciplineIds = ref<number[] | null>(null);

    const { options, locationsConstraints } = useTopsOptions(
      projectPlaces,
      selectedIds,
      definition,
      skipPlaceIds,
      skipDisciplineIds,
    );

    // Constraint should be returned
    expect(locationsConstraints).toHaveLength(1);
    expect(locationsConstraints[0].limit).toBe(2);

    // Gent Hospital 1 & 2 are selected (disabled)
    expect(options.value[0].selected).toBe(true);
    expect(options.value[0].disable).toBe(true);
    expect(options.value[1].selected).toBe(true);
    expect(options.value[1].disable).toBe(true);

    // Gent Hospital 3 should be disabled due to limit reached
    expect(options.value[2].selected).toBe(false);
    expect(options.value[2].locationsLimitReached).toBe(true);
    expect(options.value[2].disable).toBe(true);

    // Antwerpen Hospital should still be available
    expect(options.value[3].selected).toBe(false);
    expect(options.value[3].locationsLimitReached).toBe(false);
    expect(options.value[3].disable).toBe(false);
  });

  it('builds locationsMap from project places', () => {
    const projectPlaces = ref<ProjectPlace[]>([
      createProjectPlace({ id: 1, Place: { id: 1, Location: { code: 'gent', name: 'Gent' } } as Place }),
      createProjectPlace({ id: 2, Place: { id: 2, Location: { code: 'antwerpen', name: 'Antwerpen' } } as Place }),
    ]);
    const selectedIds = ref<number[]>([]);
    const definition = ref(createDefinition());
    const skipPlaceIds = ref<number[]>([]);
    const skipDisciplineIds = ref<number[] | null>(null);

    const { locationsMap } = useTopsOptions(projectPlaces, selectedIds, definition, skipPlaceIds, skipDisciplineIds);

    expect(locationsMap.value['gent'].name).toBe('Gent');
    expect(locationsMap.value['antwerpen'].name).toBe('Antwerpen');
  });

  it('is reactive to selectedIds changes', () => {
    const projectPlaces = ref<ProjectPlace[]>([
      createProjectPlace({
        id: 1,
        Place: { id: 1, name: 'Hospital A', Location: { code: 'gent', name: 'Gent' } } as Place,
      }),
      createProjectPlace({
        id: 2,
        Place: { id: 2, name: 'Hospital B', Location: { code: 'gent', name: 'Gent' } } as Place,
      }),
    ]);
    const selectedIds = ref<number[]>([]);
    const definition = ref(
      createDefinition({
        constraints: [{ code: 'locations', location_codes: ['gent'], limit: 1 } as TopsLocationsConstraint],
      }),
    );
    const skipPlaceIds = ref<number[]>([]);
    const skipDisciplineIds = ref<number[] | null>(null);

    const { options } = useTopsOptions(projectPlaces, selectedIds, definition, skipPlaceIds, skipDisciplineIds);

    // Initially both are available
    expect(options.value[0].disable).toBe(false);
    expect(options.value[1].disable).toBe(false);

    // Select one
    selectedIds.value = [1];

    // Now first is selected (disabled), second is limit-reached (disabled)
    expect(options.value[0].selected).toBe(true);
    expect(options.value[0].disable).toBe(true);
    expect(options.value[1].locationsLimitReached).toBe(true);
    expect(options.value[1].disable).toBe(true);
  });
});
