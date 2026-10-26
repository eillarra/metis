import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';

import { useStore } from '../store';

const apiGet = vi.hoisted(() => vi.fn());

vi.mock('@/axios.ts', () => ({
  api: { get: apiGet },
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
});
