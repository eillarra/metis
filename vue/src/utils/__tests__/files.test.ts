import { describe, it, expect, vi } from 'vitest';
import { get_internship_auto_files } from '../files';

vi.mock('vue-i18n', () => ({
  useI18n: () => ({
    locale: { value: 'nl' },
  }),
}));

describe('get_internship_auto_files', () => {
  it('returns empty array if no education or internship', () => {
    expect(get_internship_auto_files(undefined, undefined)).toEqual([]);
    // @ts-expect-error -- intentionally invalid arguments
    expect(get_internship_auto_files({}, undefined)).toEqual([]);
    // @ts-expect-error -- intentionally invalid arguments
    expect(get_internship_auto_files(undefined, {})).toEqual([]);
  });

  it('returns empty array if no generated_document_types configured', () => {
    const education = { configuration: { timesheets: [], generated_document_types: [] } } as any;
    const internship = { uuid: '123', discipline: 1, tags: [] } as any;

    const files = get_internship_auto_files(education, internship);

    expect(files).toEqual([]);
  });

  it('returns generated files from generated_document_types config', () => {
    const education = {
      configuration: {
        timesheets: [],
        generated_document_types: [
          { code: 'logboek', title: { nl: 'Logboek', en: 'Logbook' } },
          {
            code: 'affiche',
            title: { nl: 'Affiche', en: 'Poster' },
            template: 'pdfs/_custom/geneeskunde/internship_affiche.html',
          },
        ],
      },
    } as any;
    const internship = { uuid: '123', discipline: 1, tags: [] } as any;

    const files = get_internship_auto_files(education, internship);

    expect(files).toHaveLength(2);
    expect(files[0]).toEqual({
      url: '/files/i/123_logboek.pdf',
      description: 'Logboek',
      tags: ['_visible:student'],
    });
    expect(files[1]).toEqual({
      url: '/files/i/123_affiche.pdf',
      description: 'Affiche',
      tags: ['_visible:student'],
    });
  });

  it('falls back to English title if locale missing', () => {
    const education = {
      configuration: {
        timesheets: [],
        generated_document_types: [{ code: 'logboek', title: { en: 'Logbook' } }],
      },
    } as any;
    const internship = { uuid: 'abc', discipline: 1, tags: [] } as any;

    const files = get_internship_auto_files(education, internship);

    expect(files).toHaveLength(1);
    expect(files[0].description).toBe('Logbook');
  });
});
