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
    store.project = { rel_internships: '/api/v1/projects/1/internships/' } as unknown as Project;
    store.students = [{ student_set: [] } as unknown as StudentUser];

    apiGet.mockResolvedValue({ data: { detail: 'Internal Server Error' } });

    await store.fetchInternships();

    expect(() => store.internships).not.toThrow();
    expect(store.internships).toEqual([]);
  });
});