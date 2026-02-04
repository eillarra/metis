import { describe, it, expect, vi } from 'vitest';
import { get_internship_auto_files } from '../files';

vi.mock('vue-i18n', () => ({
  useI18n: () => ({
    locale: { value: 'nl' },
  }),
}));

describe('get_internship_auto_files', () => {
  it('returns empty array if no education or internship', () => {
    // @ts-ignore
    expect(get_internship_auto_files(undefined, undefined)).toEqual([]);
    // @ts-ignore
    expect(get_internship_auto_files({}, undefined)).toEqual([]);
    // @ts-ignore
    expect(get_internship_auto_files(undefined, {})).toEqual([]);
  });

  it('adds default logbook file', () => {
    const education = { configuration: { timesheets: [] } } as any;
    const internship = { uuid: '123', discipline: 1, tags: [] } as any;

    const files = get_internship_auto_files(education, internship);

    expect(files).toHaveLength(1);
    expect(files[0]).toEqual({
      url: '/files/i/123_logboek.pdf',
      description: 'Logboek',
      tags: ['_visible:student'],
    });
  });

  it('adds extra timesheets if configuration matches logic', () => {
    const education = {
      configuration: {
        timesheets: [
          {
            discipline_id: 1,
            template: true,
            code: 'extra',
            title: { nl: 'Extra Logboek' },
            visible: ['student'],
          },
        ],
      },
    } as any;
    const internship = { uuid: '123', discipline: 1, tags: [] } as any;

    const files = get_internship_auto_files(education, internship, 'student'); // Match role

    expect(files).toHaveLength(2);
    expect(files[1]).toEqual({
      url: '/files/i/123_extra.pdf',
      description: 'Extra Logboek',
      tags: ['_visible:student'],
    });
  });

  it('does not add extra timesheets if role mismatch', () => {
    const education = {
      configuration: {
        timesheets: [
          {
            discipline_id: 1,
            template: true,
            code: 'extra',
            title: { nl: 'Extra Logboek' },
            visible: ['student'],
          },
        ],
      },
    } as any;
    const internship = { uuid: '123', discipline: 1, tags: [] } as any;

    const files = get_internship_auto_files(education, internship, 'mentor'); // Mismatch

    expect(files).toHaveLength(1); // Only default logbook
  });
});
