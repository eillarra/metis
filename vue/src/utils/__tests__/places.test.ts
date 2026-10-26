import { describe, expect, it } from 'vitest';

import { apply_umbrella_members, get_member_place_options } from '../places';

function makePlace(over: Partial<Place> = {}): Place {
  return {
    id: 1,
    name: 'Place',
    code: 'code',
    parent: null,
    children: [],
    ...over,
  } as unknown as Place;
}

describe('get_member_place_options', () => {
  it('offers the places without an umbrella or member places', () => {
    const options = get_member_place_options(
      [
        makePlace({ id: 1, name: 'Umbrella', code: 'u', is_umbrella: true }),
        makePlace({ id: 2, name: 'Free place', code: 'f' }),
        makePlace({ id: 3, name: 'Member', code: 'm', parent: 1 }),
        makePlace({ id: 4, name: 'Parent', code: 'p', children: [{ id: 5, name: 'Child', code: 'c' }] }),
      ],
      1,
      [],
    );

    expect(options).toEqual([{ label: 'Free place (f)', value: 2 }]);
  });

  it('does not offer places that already belong to the umbrella', () => {
    const options = get_member_place_options([makePlace({ id: 2, name: 'Member', code: 'm' })], 1, [2]);

    expect(options).toEqual([]);
  });

  it('does not offer the umbrella itself', () => {
    expect(get_member_place_options([makePlace({ id: 1, name: 'Umbrella', code: 'u' })], 1, [])).toEqual([]);
  });
});

describe('apply_umbrella_members', () => {
  it('updates the umbrella children and the parent of the linked and unlinked places', () => {
    const umbrella = makePlace({ id: 10, name: 'Umbrella', is_umbrella: true, children: [] });
    const added = makePlace({ id: 11, name: 'Added', parent: null });
    const removed = makePlace({ id: 12, name: 'Removed', parent: 10, parent_name: 'Umbrella' });
    const unchanged = makePlace({ id: 13, name: 'Other', parent: null });

    const places = apply_umbrella_members(
      [umbrella, added, removed, unchanged],
      umbrella,
      [{ id: 11, name: 'Added', code: 'A' }],
      { add: [11], remove: [12] },
    );

    expect(places[0].children).toEqual([{ id: 11, name: 'Added', code: 'A' }]);
    expect(places[1].parent).toBe(10);
    expect(places[1].parent_name).toBe('Umbrella');
    expect(places[2].parent).toBeNull();
    expect(places[2].parent_name).toBeNull();
    expect(places[3]).toBe(unchanged);
  });
});
