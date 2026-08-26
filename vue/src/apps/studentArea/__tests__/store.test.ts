import { describe, it, expect, beforeEach } from 'vitest';
import { createPinia, setActivePinia } from 'pinia';

import { useStore } from '../store';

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
