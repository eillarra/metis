import { describe, it, expect, beforeEach, afterEach, vi, type Mock } from 'vitest';
import { createPinia, setActivePinia } from 'pinia';

import { api } from '@/axios.ts';

import { useStore } from '../store';

vi.mock('@/axios.ts', () => ({
  api: { get: vi.fn() },
}));

function makeEducation(projectTextTypes: ProjectTextEntryType[]): EducationTiny {
  return {
    id: 1,
    name: 'Test education',
    code: 'test',
    short_name: 'test',
    office_email: 'office@example.com',
    configuration: {
      allow_different_blocks_per_user_in_project: false,
      automatic_internship_approval: false,
      project_text_types: projectTextTypes,
      send_welcome_email: false,
      has_certificate: false,
      student_can_update_dates: false,
      student_sees_non_approved_internships: false,
    } as unknown as EducationConfig,
  } as unknown as EducationTiny;
}

function makeText(code: string, id: number): TextEntry {
  return {
    id,
    self: '/api/v1/texts/' + id + '/',
    code,
    version: 1,
    title_en: code + ' en',
    title_nl: code + ' nl',
    text_en: '',
    text_nl: '',
    updated_at: '',
    updated_by: {} as UserTiny,
  } as TextEntry;
}

describe('studentArea store - textsToSign', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it('omits configured text types that have no matching project text', () => {
    const store = useStore();

    store.setData(
      makeEducation([
        { code: 'welcome', title: { en: 'Welcome', nl: 'Welkom' }, signature_required: true },
        { code: 'missing', title: { en: 'Missing', nl: 'Ontbreekt' }, signature_required: true },
        { code: 'no_sign', title: { en: 'No sign', nl: 'Geen handtekening' }, signature_required: false },
      ]),
      [],
      [],
      {} as Project,
      [makeText('welcome', 10)],
      [],
      [],
      [],
    );

    const codes = store.textsToSign.map((text) => text.code);
    expect(codes).toEqual(['welcome']);
    // Regression: previously the missing entry was cast to TextEntry and surfaced as undefined,
    // causing `Cannot read properties of undefined (reading 'id')` in SignatureTaskList.vue.
    expect(store.textsToSign.every((text) => text.id !== undefined)).toBe(true);
  });

  it('returns empty array when no project texts are loaded', () => {
    const store = useStore();

    store.setData(
      makeEducation([{ code: 'welcome', title: { en: 'Welcome', nl: 'Welkom' }, signature_required: true }]),
      [],
      [],
      {} as Project,
      [],
      [],
      [],
      [],
    );

    expect(store.textsToSign).toEqual([]);
  });
});

function seedForInit(store: ReturnType<typeof useStore>): void {
  const project = { id: 7, name: 'Project', full_name: 'Education / Project' } as Project;
  const student = {
    id: 42,
    Project: project,
    rel_form_responses: '/api/v1/rel/35/42/form-responses/',
  } as unknown as Student;

  store.setData(makeEducation([]), [project], [student], project, [], [], [], []);
}

describe('studentArea store - init', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('still fetches signatures when the form responses request fails', async () => {
    (api.get as Mock).mockImplementation((url: string) => {
      if (url.includes('form-responses')) {
        return Promise.reject(new Error('forbidden'));
      }
      return Promise.resolve({ data: [{ id: 1, object_id: 10 }] });
    });

    const store = useStore();
    seedForInit(store);

    await store.init();

    expect(api.get).toHaveBeenCalledWith('/user/student/signatures/', { timeout: 15000 });
    expect(store.signatures).toEqual([{ id: 1, object_id: 10 }]);
    expect(store.initFailed).toBe(true);
    expect(store.initializing).toBe(false);
  });

  it('resolves when both requests fail', async () => {
    (api.get as Mock).mockRejectedValue(new Error('offline'));

    const store = useStore();
    seedForInit(store);

    await expect(store.init()).resolves.toBeUndefined();

    expect(store.formResponses).toEqual([]);
    expect(store.signatures).toBeUndefined();
    expect(store.initFailed).toBe(true);
    expect(store.initializing).toBe(false);
  });

  it('marks the initialisation as ready when both requests succeed', async () => {
    (api.get as Mock).mockImplementation((url: string) => {
      if (url.includes('form-responses')) {
        return Promise.resolve({ data: [{ id: 3 }] });
      }
      return Promise.resolve({ data: [{ id: 1 }] });
    });

    const store = useStore();
    seedForInit(store);

    await store.init();

    expect(store.formResponses).toEqual([{ id: 3 }]);
    expect(store.signatures).toEqual([{ id: 1 }]);
    expect(store.initFailed).toBe(false);
    expect(store.initializing).toBe(false);
    expect(api.get).toHaveBeenCalledWith('/api/v1/rel/35/42/form-responses/', { timeout: 15000 });
  });

  it('keeps the last signatures when a refetch fails', async () => {
    const store = useStore();
    seedForInit(store);

    (api.get as Mock).mockResolvedValueOnce({ data: [{ id: 1, object_id: 10 }] });
    await store.fetchSignatures();
    expect(store.signatures).toEqual([{ id: 1, object_id: 10 }]);

    (api.get as Mock).mockRejectedValueOnce(new Error('offline'));
    await store.fetchSignatures();

    expect(store.signatures).toEqual([{ id: 1, object_id: 10 }]);
    expect(store.initFailed).toBe(true);
  });

  it('clears the failure when a later fetch succeeds', async () => {
    const store = useStore();
    seedForInit(store);

    (api.get as Mock).mockRejectedValueOnce(new Error('offline'));
    await store.fetchSignatures();
    expect(store.initFailed).toBe(true);

    (api.get as Mock).mockResolvedValueOnce({ data: [] });
    await store.fetchSignatures();
    expect(store.initFailed).toBe(false);
  });

  it('recovers after a retry when both requests succeed', async () => {
    (api.get as Mock).mockRejectedValue(new Error('offline'));

    const store = useStore();
    seedForInit(store);

    await store.init();
    expect(store.initFailed).toBe(true);

    (api.get as Mock).mockImplementation((url: string) =>
      Promise.resolve({ data: url.includes('form-responses') ? [{ id: 3 }] : [{ id: 1 }] }),
    );

    await store.init();

    expect(store.formResponses).toEqual([{ id: 3 }]);
    expect(store.signatures).toEqual([{ id: 1 }]);
    expect(store.initFailed).toBe(false);
    expect(store.initializing).toBe(false);
  });

  it('marks the init as failed when there is no student', async () => {
    (api.get as Mock).mockResolvedValue({ data: [] });

    const store = useStore();
    store.setData(makeEducation([]), [], [], {} as Project, [], [], [], []);

    await store.init();

    expect(api.get).toHaveBeenCalledTimes(1);
    expect(api.get).toHaveBeenCalledWith('/user/student/signatures/', { timeout: 15000 });
    expect(store.initFailed).toBe(true);
    expect(store.initializing).toBe(false);
  });

  it('ignores a second init while the first is running', async () => {
    (api.get as Mock).mockImplementation(() => new Promise((resolve) => setTimeout(() => resolve({ data: [] }), 0)));

    const store = useStore();
    seedForInit(store);

    const first = store.init();
    const second = store.init();
    await Promise.all([first, second]);

    expect(api.get).toHaveBeenCalledTimes(2);
  });
});
