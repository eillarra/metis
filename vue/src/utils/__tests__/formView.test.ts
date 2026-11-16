import { describe, expect, it } from 'vitest';

import { buildFormView } from '../formView';

const L = (nl: string, en: string): Translation => ({ nl, en });

const definition = {
  fieldsets: [
    {
      legend: L('Stageinformatie', 'Internship information'),
      description: L('Vul in.', 'Fill in.'),
      fields: [
        { type: 'text', code: 'voorkennis', label: L('Voorkennis', 'Prior knowledge') },
        {
          type: 'option_group',
          code: 'bereikbaarheid',
          label: L('Bereikbaarheid', 'Accessibility'),
          options: [
            { value: 'fiets', label: L('Fiets voorzien', 'Bicycle provided') },
            { value: 'auto', label: L('Eigen auto', 'Own car') },
          ],
        },
        {
          type: 'option_group',
          code: 'pathologieen',
          label: L('Pathologieën', 'Pathologies'),
          multiple: true,
          options: [
            { value: 'dysfagie', label: L('Dysfagie', 'Dysphagia') },
            { value: 'other', label: L('Andere', 'Other') },
          ],
          other_option: 'other',
        },
      ],
    },
    {
      legend: L('Praktisch', 'Practical'),
      fields: [
        {
          type: 'option_grid',
          code: 'uurroster',
          label: L('Uurrooster', 'Timetable'),
          multiple: true,
          options: [
            { value: 'VM', label: L('VM', 'AM') },
            { value: 'NM', label: L('NM', 'PM') },
          ],
          rows: [
            { value: 'maandag', label: L('Maandag', 'Monday') },
            { value: 'dinsdag', label: L('Dinsdag', 'Tuesday') },
          ],
        },
        {
          type: 'option_grid',
          code: 'bereikbaarheid_per_dag',
          label: L('Per dag', 'Per day'),
          options: [
            { value: 'VM', label: L('VM', 'AM') },
            { value: 'NM', label: L('NM', 'PM') },
          ],
          rows: [{ value: 'maandag', label: L('Maandag', 'Monday') }],
          // A single-choice grid stores one value per row.
          multiple: false,
        },
        {
          type: 'composite',
          code: 'contactmomenten',
          label: L('Contactmomenten', 'Contact moments'),
          fields: [
            { type: 'text', code: 'naam', label: L('Naam', 'Name') },
            {
              type: 'select',
              code: 'rol',
              label: L('Rol', 'Role'),
              options: [{ value: 'mentor', label: L('Mentor', 'Mentor') }],
            },
            {
              type: 'option_group',
              code: 'sfeer',
              label: L('Sfeer', 'Atmosphere'),
              multiple: true,
              options: [{ value: 'rustig', label: L('Rustig', 'Quiet') }],
            },
          ],
        },
      ],
    },
    {
      rule: { type: 'equals', field: 'voorkennis', value: 'toon' },
      legend: L('Verborgen', 'Hidden'),
      fields: [{ type: 'text', code: 'verborgen', label: L('Verborgen', 'Hidden') }],
    },
  ],
} as unknown as CustomFormDefinition;

const data = {
  voorkennis: 'iets',
  bereikbaarheid: 'fiets',
  pathologieen: ['dysfagie', 'other'],
  pathologieen__other: 'Autisme',
  uurroster: ['maandag_VM', 'dinsdag_NM'],
  bereikbaarheid_per_dag: { maandag: 'NM' },
  verborgen: 'moet weg',
  contactmomenten: [{ naam: 'Praatgroep', rol: 'mentor', sfeer: ['rustig'] }],
} as unknown as CustomFormData;

describe('buildFormView', () => {
  it('shows the labels, the values and the free text of an "other" option', () => {
    const [section] = buildFormView(definition, data, 'en');

    expect(section.legend).toBe('Internship information');
    expect(section.description).toBe('Fill in.');
    expect(section.fields[0]).toEqual({ label: 'Prior knowledge', kind: 'text', text: 'iets' });
    expect(section.fields[1]).toEqual({ label: 'Accessibility', kind: 'text', text: 'Bicycle provided' });
    expect(section.fields[2]).toEqual({ label: 'Pathologies', kind: 'text', text: 'Dysphagia, Other (Autisme)' });
  });

  it('shows a multiple grid as rows and columns', () => {
    const [, section] = buildFormView(definition, data, 'en');

    expect(section.fields[0]).toEqual({
      label: 'Timetable',
      kind: 'grid',
      columns: ['AM', 'PM'],
      rows: [
        { label: 'Monday', cells: [true, false] },
        { label: 'Tuesday', cells: [false, true] },
      ],
    });
  });

  it('shows a single grid and a composite field as text and as a table', () => {
    const [, section] = buildFormView(definition, data, 'en');

    expect(section.fields[1]).toEqual({ label: 'Per day', kind: 'text', text: 'Monday: PM' });
    expect(section.fields[2]).toEqual({
      label: 'Contact moments',
      kind: 'table',
      columns: ['Name', 'Role', 'Atmosphere'],
      tableRows: [['Praatgroep', 'Mentor', 'Quiet']],
    });
  });

  it('leaves out a fieldset that its rule hides', () => {
    const sections = buildFormView(definition, data, 'nl');

    expect(sections).toHaveLength(2);
    expect(sections.map((section) => section.legend)).toEqual(['Stageinformatie', 'Praktisch']);
  });

  it('keeps empty fields in sight', () => {
    const [, section] = buildFormView(
      definition,
      {
        voorkennis: 'iets',
        uurroster: [],
        bereikbaarheid_per_dag: {},
        contactmomenten: [],
      } as unknown as CustomFormData,
      'nl',
    );

    expect(section.fields[0]).toEqual({
      label: 'Uurrooster',
      kind: 'grid',
      columns: ['VM', 'NM'],
      rows: [
        { label: 'Maandag', cells: [false, false] },
        { label: 'Dinsdag', cells: [false, false] },
      ],
    });
    expect(section.fields[1]).toEqual({ label: 'Per dag', kind: 'text', text: '' });
    expect(section.fields[2]).toEqual({
      label: 'Contactmomenten',
      kind: 'table',
      columns: ['Naam', 'Rol', 'Sfeer'],
      tableRows: [],
    });
  });

  it('shows the free text of a single "other" option', () => {
    const definition = {
      fieldsets: [
        {
          fields: [
            {
              type: 'option_group',
              code: 'keuze',
              label: L('Keuze', 'Choice'),
              options: [{ value: 'other', label: L('Andere', 'Other') }],
              other_option: 'other',
            },
          ],
        },
      ],
    } as unknown as CustomFormDefinition;

    const [selected] = buildFormView(
      definition,
      { keuze: 'other', keuze__other: 'Autisme' } as unknown as CustomFormData,
      'en',
    );
    expect(selected.fields[0]).toEqual({ label: 'Choice', kind: 'text', text: 'Other (Autisme)' });

    // The free text belongs to the "other" option: without that option selected it is
    // dropped, just like it is when another option was chosen.
    const [orphaned] = buildFormView(
      definition,
      { keuze: '', keuze__other: 'Autisme' } as unknown as CustomFormData,
      'en',
    );
    expect(orphaned.fields[0]).toEqual({ label: 'Choice', kind: 'text', text: '' });

    const [otherChoice] = buildFormView(
      definition,
      { keuze: 'anders', keuze__other: 'Autisme' } as unknown as CustomFormData,
      'en',
    );
    expect(otherChoice.fields[0]).toEqual({ label: 'Choice', kind: 'text', text: 'anders' });
  });

  it('matches an option label even when the stored value has another type', () => {
    const numericOption = {
      fieldsets: [
        {
          fields: [
            {
              type: 'option_group',
              code: 'uren',
              label: L('Uren', 'Hours'),
              options: [{ value: 1, label: L('Een uur', 'One hour') }],
              other_option: '1',
            },
          ],
        },
      ],
    } as unknown as CustomFormDefinition;

    const [section] = buildFormView(numericOption, { uren: '1', uren__1: 'extra' } as unknown as CustomFormData, 'en');

    expect(section.fields[0]).toEqual({ label: 'Hours', kind: 'text', text: 'One hour (extra)' });
  });

  it('keeps a malformed composite row from breaking the view', () => {
    const composite = {
      fieldsets: [
        {
          fields: [
            {
              type: 'composite',
              code: 'rijen',
              label: L('Rijen', 'Rows'),
              fields: [{ type: 'text', code: 'naam', label: L('Naam', 'Name') }],
            },
          ],
        },
      ],
    } as unknown as CustomFormDefinition;

    const [section] = buildFormView(composite, { rijen: [null] } as unknown as CustomFormData, 'en');

    expect(section.fields[0]).toEqual({ label: 'Rows', kind: 'table', columns: ['Name'], tableRows: [['']] });
  });

  it('prints an object value of an unknown field type as text', () => {
    const unknownType = {
      fieldsets: [{ fields: [{ type: 'mystery', code: 'waarde', label: L('Waarde', 'Value') }] }],
    } as unknown as CustomFormDefinition;

    const [section] = buildFormView(unknownType, { waarde: { a: 1 } } as unknown as CustomFormData, 'en');

    expect(section.fields[0]).toEqual({ label: 'Value', kind: 'text', text: '{"a":1}' });
  });

  it('shows every input type as text', () => {
    const inputs = {
      fieldsets: [
        {
          legend: L('Invoer', 'Input'),
          fields: [
            { type: 'text', code: 'tekst', label: L('Tekst', 'Text') },
            { type: 'textarea', code: 'toelichting', label: L('Toelichting', 'Explanation') },
            { type: 'number', code: 'aantal', label: L('Aantal', 'Amount') },
            { type: 'date', code: 'datum', label: L('Datum', 'Date') },
            { type: 'time', code: 'tijd', label: L('Tijd', 'Time') },
            { type: 'datetime', code: 'moment', label: L('Moment', 'Moment') },
            { type: 'email', code: 'email', label: L('E-mail', 'E-mail') },
            { type: 'tel', code: 'telefoon', label: L('Telefoon', 'Phone') },
            { type: 'url', code: 'website', label: L('Website', 'Website') },
          ],
        },
      ],
    } as unknown as CustomFormDefinition;

    const values = {
      tekst: 'iets',
      toelichting: 'eerste regel\ntweede regel',
      aantal: 3,
      datum: '2026-01-02',
      tijd: '09:30',
      moment: '2026-01-02T09:30',
      email: 'jan@example.com',
      telefoon: '0123456789',
      website: 'https://example.com',
    } as unknown as CustomFormData;

    const [section] = buildFormView(inputs, values, 'en');

    expect(section.fields).toEqual([
      { label: 'Text', kind: 'text', text: 'iets' },
      { label: 'Explanation', kind: 'text', text: 'eerste regel\ntweede regel' },
      { label: 'Amount', kind: 'text', text: '3' },
      { label: 'Date', kind: 'text', text: '2026-01-02' },
      { label: 'Time', kind: 'text', text: '09:30' },
      { label: 'Moment', kind: 'text', text: '2026-01-02T09:30' },
      { label: 'E-mail', kind: 'text', text: 'jan@example.com' },
      { label: 'Phone', kind: 'text', text: '0123456789' },
      { label: 'Website', kind: 'text', text: 'https://example.com' },
    ]);

    const [dutch] = buildFormView(inputs, { tekst: 'iets' } as unknown as CustomFormData, 'nl');
    expect(dutch.legend).toBe('Invoer');
    expect(dutch.fields[0]).toEqual({ label: 'Tekst', kind: 'text', text: 'iets' });
  });

  it('shows single and multiple choices of both types by their label', () => {
    const choices = {
      fieldsets: [
        {
          fields: [
            {
              type: 'select',
              code: 'een',
              label: L('Een', 'One'),
              options: [
                { value: 'a', label: L('A', 'A') },
                { value: 'b', label: L('B', 'B') },
              ],
            },
            {
              type: 'select',
              code: 'vele',
              label: L('Vele', 'Many'),
              multiple: true,
              options: [
                { value: 'a', label: L('A', 'A') },
                { value: 'b', label: L('B', 'B') },
              ],
            },
            {
              type: 'option_group',
              code: 'groep',
              label: L('Groep', 'Group'),
              options: [
                { value: 'a', label: L('A', 'A') },
                { value: 'b', label: L('B', 'B') },
              ],
            },
            {
              type: 'option_group',
              code: 'groepen',
              label: L('Groepen', 'Groups'),
              multiple: true,
              options: [
                { value: 'a', label: L('A', 'A') },
                { value: 'b', label: L('B', 'B') },
              ],
            },
          ],
        },
      ],
    } as unknown as CustomFormDefinition;

    const [section] = buildFormView(
      choices,
      { een: 'a', vele: ['a', 'b'], groep: 'b', groepen: ['b', 'a'] } as unknown as CustomFormData,
      'en',
    );

    expect(section.fields).toEqual([
      { label: 'One', kind: 'text', text: 'A' },
      { label: 'Many', kind: 'text', text: 'A, B' },
      { label: 'Group', kind: 'text', text: 'B' },
      { label: 'Groups', kind: 'text', text: 'B, A' },
    ]);
  });

  it('falls back to the stored value when the option no longer exists', () => {
    const choices = {
      fieldsets: [
        {
          fields: [
            {
              type: 'select',
              code: 'een',
              label: L('Een', 'One'),
              options: [{ value: 'a', label: L('A', 'A') }],
            },
            {
              type: 'option_group',
              code: 'vele',
              label: L('Vele', 'Many'),
              multiple: true,
              options: [{ value: 'a', label: L('A', 'A') }],
            },
            {
              type: 'select',
              code: 'kapot',
              label: L('Kapot', 'Broken'),
              options: [{ value: 'a', label: L('A', 'A') }],
            },
          ],
        },
      ],
    } as unknown as CustomFormDefinition;

    const [section] = buildFormView(
      choices,
      { een: 'verwijderd', vele: ['verwijderd'], kapot: { a: 1 } } as unknown as CustomFormData,
      'en',
    );

    expect(section.fields).toEqual([
      { label: 'One', kind: 'text', text: 'verwijderd' },
      { label: 'Many', kind: 'text', text: 'verwijderd' },
      { label: 'Broken', kind: 'text', text: '{"a":1}' },
    ]);
  });

  it('falls back to the stored shape for a grid without a multiple flag', () => {
    const grids = {
      fieldsets: [
        {
          fields: [
            {
              type: 'option_grid',
              code: 'meer',
              label: L('Meer', 'Multiple'),
              options: [
                { value: 'VM', label: L('VM', 'AM') },
                { value: 'NM', label: L('NM', 'PM') },
              ],
              rows: [{ value: 'maandag', label: L('Maandag', 'Monday') }],
            },
            {
              type: 'option_grid',
              code: 'een',
              label: L('Een', 'Single'),
              options: [
                { value: 'VM', label: L('VM', 'AM') },
                { value: 'NM', label: L('NM', 'PM') },
              ],
              rows: [{ value: 'maandag', label: L('Maandag', 'Monday') }],
            },
            {
              type: 'option_grid',
              code: 'leeg',
              label: L('Leeg', 'Empty'),
              options: [
                { value: 'VM', label: L('VM', 'AM') },
                { value: 'NM', label: L('NM', 'PM') },
              ],
              rows: [{ value: 'maandag', label: L('Maandag', 'Monday') }],
            },
          ],
        },
      ],
    } as unknown as CustomFormDefinition;

    const [section] = buildFormView(
      grids,
      { meer: ['maandag_VM'], een: { maandag: 'NM' } } as unknown as CustomFormData,
      'en',
    );

    expect(section.fields[0]).toEqual({
      label: 'Multiple',
      kind: 'grid',
      columns: ['AM', 'PM'],
      rows: [{ label: 'Monday', cells: [true, false] }],
    });
    expect(section.fields[1]).toEqual({ label: 'Single', kind: 'text', text: 'Monday: PM' });
    // Without a value the backend default (multiple) applies.
    expect(section.fields[2]).toEqual({
      label: 'Empty',
      kind: 'grid',
      columns: ['AM', 'PM'],
      rows: [{ label: 'Monday', cells: [false, false] }],
    });
  });

  it('shows date, time and choice subfields of a composite field', () => {
    const composite = {
      fieldsets: [
        {
          fields: [
            {
              type: 'composite',
              code: 'momenten',
              label: L('Momenten', 'Moments'),
              fields: [
                { type: 'date', code: 'dag', label: L('Dag', 'Day') },
                { type: 'time', code: 'uur', label: L('Uur', 'Time') },
                {
                  type: 'option_group',
                  code: 'sfeer',
                  label: L('Sfeer', 'Atmosphere'),
                  options: [{ value: 'rustig', label: L('Rustig', 'Quiet') }],
                },
                {
                  type: 'select',
                  code: 'rollen',
                  label: L('Rollen', 'Roles'),
                  multiple: true,
                  options: [
                    { value: 'mentor', label: L('Mentor', 'Mentor') },
                    { value: 'student', label: L('Student', 'Student') },
                  ],
                },
              ],
            },
          ],
        },
      ],
    } as unknown as CustomFormDefinition;

    const [section] = buildFormView(
      composite,
      {
        momenten: [{ dag: '2026-01-02', uur: '09:30', sfeer: 'rustig', rollen: ['mentor', 'student'] }],
      } as unknown as CustomFormData,
      'en',
    );

    expect(section.fields[0]).toEqual({
      label: 'Moments',
      kind: 'table',
      columns: ['Day', 'Time', 'Atmosphere', 'Roles'],
      tableRows: [['2026-01-02', '09:30', 'Quiet', 'Mentor, Student']],
    });
  });
});
