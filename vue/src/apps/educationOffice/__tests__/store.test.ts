import { beforeEach, describe, expect, it, vi } from 'vitest';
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
});
