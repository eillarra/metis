import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';

import { useStore } from '../store';

const apiGet = vi.hoisted(() => vi.fn());
const apiPost = vi.hoisted(() => vi.fn());

vi.mock('@/axios.ts', () => ({
  api: { get: apiGet, post: apiPost },
}));

describe('educationOffice store', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    apiGet.mockResolvedValue({ data: [] });
  });

  it('keeps internships empty when the API returns a non-array payload', async () => {
    // Regression METIS-FRONTEND-7D: an error payload must not crash the
    // internships computed, which maps over the fetched internships.
    const store = useStore();
    store.projects = [{ id: 1, rel_internships: '/api/v1/projects/1/internships/', periods: [] } as unknown as Project];
    store.selectedProjectId = 1;

    apiGet.mockImplementation((url?: string) => {
      const path = url ?? '';
      if (path.includes('internships')) {
        return Promise.resolve({ data: { detail: 'Internal Server Error' } });
      }
      if (path.includes('students')) {
        return Promise.resolve({ data: [{ student_set: [] }] });
      }
      return Promise.resolve({ data: [] });
    });

    await store.fetchInternships();

    expect(() => store.internships).not.toThrow();
    expect(store.internships).toEqual([]);
  });

  it('does not expose a previous project places after switching project', async () => {
    // Regression: the questioning email preview sent a place of the previously
    // selected project, so the API refused it with
    // "You do not have permission to render this email with this data." (403).
    const store = useStore();
    store.projects = [
      { id: 1, rel_places: '/api/v1/projects/1/places/', periods: [] },
      { id: 2, rel_places: '/api/v1/projects/2/places/', periods: [] },
    ] as unknown as Project[];

    store.selectedProjectId = 2;
    await flushPromises(); // settle the refetch that selecting a project triggers

    const placesForProject2 = [{ id: 100, project: 2, place: { tags: [] }, disciplines: [], availability_set: [] }];
    apiGet.mockImplementation((url?: string) =>
      Promise.resolve({ data: (url ?? '').includes('/2/places') ? placesForProject2 : [] }),
    );
    await store.init();
    expect(store.projectPlaces.map((projectPlace) => projectPlace.id)).toEqual([100]);

    apiGet.mockResolvedValue({ data: [] });
    store.selectedProjectId = 1;
    expect(store.projectPlaces).toEqual([]);

    await flushPromises();
  });

  it('does not show the previous project internships while the new project is loading', async () => {
    // Regression: switching project (academic year) in the allocation table showed the
    // previous project's internships as soon as the new project's students arrived,
    // before its own internships were fetched.
    const store = useStore();
    store.projects = [
      {
        id: 1,
        rel_students: '/api/v1/projects/1/students/',
        rel_internships: '/api/v1/projects/1/internships/',
        rel_places: '/api/v1/projects/1/places/',
        periods: [],
      },
      {
        id: 2,
        rel_students: '/api/v1/projects/2/students/',
        rel_internships: '/api/v1/projects/2/internships/',
        rel_places: '/api/v1/projects/2/places/',
        periods: [],
      },
    ] as unknown as Project[];

    apiGet.mockImplementation((url?: string) => {
      const path = url ?? '';
      if (path.includes('students')) {
        return Promise.resolve({
          data: [{ id: 1, name: 'Student A', student_set: [{ id: 10, project: 1, tags: [] }] }],
        });
      }
      if (path.includes('internships')) {
        return Promise.resolve({ data: [{ id: 20, student: 10, tags: [] }] });
      }
      if (path.includes('places')) {
        return Promise.resolve({
          data: [{ id: 30, project: 1, place: { id: 40, tags: [] }, disciplines: [], availability_set: [] }],
        });
      }
      return Promise.resolve({ data: [] });
    });

    store.selectedProjectId = 1;
    await flushPromises();
    expect(store.internships.map((internship) => internship.id)).toEqual([20]);
    expect(store.projectPlaces.map((projectPlace) => projectPlace.id)).toEqual([30]);

    // Only the new project's students arrive; every other request stays pending.
    let resolveStudents: ((value: { data: unknown }) => void) | undefined;
    apiGet.mockImplementation((url?: string) => {
      if ((url ?? '').includes('/2/students')) {
        return new Promise((resolve) => {
          resolveStudents = resolve;
        });
      }
      return new Promise(() => {});
    });

    store.selectedProjectId = 2;
    await flushPromises();

    expect(store.projectPlaces).toEqual([]);
    resolveStudents?.({ data: [{ id: 2, name: 'Student B', student_set: [{ id: 11, project: 2, tags: [] }] }] });
    await flushPromises();

    // The new students must not make the previous project's internships render.
    expect(store.students.map((student) => student.name)).toEqual(['Student B']);
    expect(store.internships).toEqual([]);
  });

  it('turns umbrella places that are no project places into pseudo project-place rows', async () => {
    const educationPlaces = [
      {
        id: 10,
        name: 'Umbrella A',
        code: 'UMB-A',
        is_umbrella: true,
        parent: null,
        type: 5,
        tags: [],
        contacts: [],
        children: [{ id: 12, name: 'Place C', code: 'C' }],
      },
      {
        id: 11,
        name: 'Umbrella B',
        code: 'UMB-B',
        is_umbrella: true,
        parent: null,
        type: 5,
        tags: [],
        contacts: [],
        children: [],
      },
      {
        id: 13,
        name: 'Umbrella D',
        code: 'UMB-D',
        is_umbrella: true,
        parent: null,
        type: 5,
        tags: [],
        contacts: [],
        children: [],
      },
      {
        id: 12,
        name: 'Place C',
        code: 'C',
        is_umbrella: false,
        parent: 10,
        parent_name: 'Umbrella A',
        type: 5,
        tags: [],
        contacts: [],
      },
      {
        id: 14,
        name: 'Umbrella E',
        code: 'UMB-E',
        is_umbrella: true,
        parent: null,
        type: 5,
        tags: [],
        contacts: [],
        children: [{ id: 15, name: 'Place F', code: 'F' }],
      },
      {
        id: 15,
        name: 'Place F',
        code: 'F',
        is_umbrella: false,
        parent: 14,
        parent_name: 'Umbrella E',
        type: 5,
        tags: [],
        contacts: [],
      },
    ];
    const projectPlaces = [
      {
        id: 100,
        project: 1,
        place: {
          id: 13,
          name: 'Umbrella D',
          code: 'UMB-D',
          is_umbrella: true,
          parent: null,
          type: 5,
          tags: [],
          contacts: [],
        },
        disciplines: [],
        availability_set: [],
      },
      {
        id: 101,
        project: 1,
        place: {
          id: 12,
          name: 'Place C',
          code: 'C',
          is_umbrella: false,
          parent: 10,
          parent_name: 'Umbrella A',
          type: 5,
          tags: [],
          contacts: [],
        },
        disciplines: [],
        availability_set: [],
      },
    ];

    const store = useStore();
    expect(store.placesReady).toBe(false);
    store.education = {
      id: 1,
      rel_places: '/api/v1/educations/1/places/',
      place_types: [{ id: 5, name: 'Type X' }],
    } as unknown as Education;
    store.projects = [
      {
        id: 1,
        rel_places: '/api/v1/projects/1/places/',
        rel_students: '/api/v1/projects/1/students/',
        periods: [],
      } as unknown as Project,
    ];
    store.selectedProjectId = 1;

    apiGet.mockImplementation((url?: string) => {
      const path = url ?? '';
      if (path.includes('students')) {
        return Promise.resolve({ data: [{ student_set: [] }] });
      }
      if (path.includes('educations/1/places')) {
        return Promise.resolve({ data: educationPlaces });
      }
      if (path.includes('projects/1/places')) {
        return Promise.resolve({ data: projectPlaces });
      }
      return Promise.resolve({ data: [] });
    });

    await store.fetchEducationPlaces();
    await store.fetchProjectPlaces();
    await flushPromises();

    expect(store.umbrellaPlaces.map((place: Place) => place.id)).toEqual([10, 11, 13, 14]);
    // Umbrella D is offered to the project directly, so it keeps its project-place row.
    // Umbrella A (member offered), B (no members) and E (member not offered here) are
    // pseudo rows, so a new, emptied or not-offered umbrella stays reachable.
    expect(store.umbrellaProjectPlaceRows.map((row) => row.place.id)).toEqual([10, 11, 14]);
    expect(store.placesReady).toBe(true);

    const row = store.umbrellaProjectPlaceRows[0] as unknown as Record<string, unknown>;
    expect(row.place).toMatchObject({ id: 10, Type: { name: 'Type X' } });
    expect(row.id).toBeNull();
    expect(row.self).toBe('');
    expect(row.disciplines).toEqual([]);
  });

  it('tracks contact changes on umbrella places in the education places', async () => {
    const store = useStore();
    store.education = {
      id: 1,
      rel_places: '/api/v1/educations/1/places/',
      place_types: [],
    } as unknown as Education;
    store.projects = [
      {
        id: 1,
        rel_places: '/api/v1/projects/1/places/',
        rel_students: '/api/v1/projects/1/students/',
        periods: [],
      } as unknown as Project,
    ];
    store.selectedProjectId = 1;

    apiGet.mockImplementation((url?: string) => {
      const path = url ?? '';
      if (path.includes('students')) {
        return Promise.resolve({ data: [{ student_set: [] }] });
      }
      if (path.includes('educations/1/places')) {
        return Promise.resolve({
          data: [
            {
              id: 10,
              name: 'Umbrella A',
              code: 'UMB-A',
              is_umbrella: true,
              parent: null,
              type: 5,
              tags: [],
              contacts: [],
            },
          ],
        });
      }
      if (path.includes('projects/1/places')) {
        return Promise.resolve({
          data: [
            {
              id: 100,
              project: 1,
              place: {
                id: 11,
                name: 'Hospital B',
                code: 'B',
                is_umbrella: false,
                parent: 10,
                type: 5,
                tags: [],
                contacts: [],
              },
              disciplines: [],
              availability_set: [],
            },
          ],
        });
      }
      return Promise.resolve({ data: [] });
    });

    await store.fetchEducationPlaces();
    await store.fetchProjectPlaces();
    await flushPromises();

    const contact = {
      id: 55,
      place: 10,
      user: { id: 1, name: 'Contact' },
      is_admin: true,
      is_mentor: false,
    } as unknown as Contact;
    store.createObj('contact', contact);
    expect((store.educationPlaces[0] as unknown as { contacts: unknown[] }).contacts).toHaveLength(1);

    // The project place's contacts are tracked on the project place row instead.
    const projectContact = {
      id: 56,
      place: 11,
      user: { id: 2, name: 'Contact 2' },
      is_admin: false,
      is_mentor: true,
    } as unknown as Contact;
    store.createObj('contact', projectContact);
    expect(store.projectPlaces[0].place.contacts).toHaveLength(1);
    store.deleteObj('contact', projectContact);
    expect(store.projectPlaces[0].place.contacts).toHaveLength(0);
  });

  it('posts the umbrella member place changes and applies them to the local place lists', async () => {
    const store = useStore();
    store.educationPlaces = [
      { id: 10, name: 'Umbrella', children: [], parent: null } as unknown as Place,
      { id: 11, name: 'Added', children: [], parent: null } as unknown as Place,
      { id: 12, name: 'Removed', children: [], parent: 10 } as unknown as Place,
    ];
    const umbrella = { self: '/api/v1/educations/1/places/10/', id: 10, name: 'Umbrella' } as Place;
    apiPost.mockResolvedValue({ data: { id: 10, children: [{ id: 11, name: 'Added', code: 'A' }] } });

    const updated = await store.setUmbrellaMembers(umbrella, { add: [11], remove: [12] });

    expect(apiPost).toHaveBeenCalledWith('/api/v1/educations/1/places/10/members/', { add: [11], remove: [12] });
    expect(store.educationPlaces[0].children).toEqual([{ id: 11, name: 'Added', code: 'A' }]);
    expect(store.educationPlaces[1].parent).toBe(10);
    expect(store.educationPlaces[2].parent).toBeNull();
    expect(updated).toEqual({ id: 10, children: [{ id: 11, name: 'Added', code: 'A' }] });
  });

  it('keeps the education places in the store when an umbrella is created or saved', async () => {
    const store = useStore();
    store.educationPlaces = [
      {
        id: 20,
        name: 'Old umbrella',
        code: 'UMB-20',
        is_umbrella: true,
        parent: null,
        children: [],
        tags: [],
        contacts: [],
      } as unknown as Place,
    ];

    store.updateObj('place', { ...store.educationPlaces[0], name: 'Renamed umbrella' } as Place);
    store.createObj('place', {
      id: 21,
      name: 'New umbrella',
      code: 'UMB-21',
      is_umbrella: true,
      parent: null,
      children: [],
      tags: [],
      contacts: [],
    } as unknown as Place);

    expect(store.educationPlaces.map((place) => place.name)).toEqual(['Renamed umbrella', 'New umbrella']);
    // The list is updated in place, so the places table keeps its rows instead of reloading.
    expect(apiGet).not.toHaveBeenCalled();
  });
});
