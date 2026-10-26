import { beforeEach, describe, expect, it, vi } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';
import { createRouter, createMemoryHistory } from 'vue-router';

import ProjectPlacesTable from '../ProjectPlacesTable.vue';
import FilesDialog from '@/components/rel/FilesDialog.vue';

const apiGet = vi.hoisted(() => vi.fn());

vi.mock('@/axios.ts', () => ({
  api: { get: apiGet },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      place: 'Place | Places',
      place_type: 'Place type',
      umbrella_place: 'Umbrella place',
      admin: 'Admin | Admins',
      mentor: 'Mentor | Mentors',
      discipline: 'Discipline | Disciplines',
      other: 'Other',
      field: { name: 'Name', code: 'Code' },
      form: {
        new: 'New',
        file: { type: { risicoanalyse: 'Risk analysis', raamovereenkomst: 'Framework agreement' } },
        place: { create: { umbrella: 'Create an umbrella place, or mark an existing place as one.' } },
      },
    },
  },
});

const router = createRouter({
  history: createMemoryHistory(),
  routes: [{ path: '/', component: { template: '<div />' } }],
});

function makePlace(overrides: Record<string, unknown>) {
  return {
    name: 'Place',
    code: 'P',
    type: 5,
    parent: null,
    parent_name: null,
    is_umbrella: false,
    is_flagged: false,
    tags: [],
    contacts: [],
    rel_files: '/api/v1/educations/1/places/1/files/',
    rel_remarks: '/api/v1/educations/1/places/1/remarks/',
    Type: { id: 5, name: 'Type X' },
    _tags_dict: {},
    ...overrides,
  };
}

function projectPlace(place: Record<string, unknown>) {
  return {
    place,
    id: 100,
    self: '/api/v1/projects/1/places/100/',
    disciplines: [],
    Disciplines: [],
    availability_set: [],
    _periods: new Set<number>(),
  } as unknown as ProjectPlace;
}

function umbrellaPlace(place: Record<string, unknown>) {
  return projectPlace({
    ...place,
    Type: { id: 5, name: 'Type X' },
    _tags_dict: {},
  });
}

describe('ProjectPlacesTable', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    apiGet.mockResolvedValue({ data: [] });
  });

  const global = {
    plugins: [i18n, Quasar, router],
  };

  it('replaces the documents indicator with the umbrella marker for umbrella rows', async () => {
    const wrapper = mount(ProjectPlacesTable, {
      props: {
        projectPlaces: [
          projectPlace(makePlace({ id: 1, name: 'Hospital A' })),
          projectPlace(makePlace({ id: 12, name: 'Place C', parent: 10, parent_name: 'Umbrella A' })),
          umbrellaPlace(makePlace({ id: 10, name: 'Umbrella A', is_umbrella: true, code: 'UMB-A' })),
        ],
      },
      global,
    });
    await flushPromises();

    const rows = wrapper.find('tbody').findAll('tr');
    expect(rows).toHaveLength(3);

    const umbrellaRow = rows[2];
    // Umbrella rows are greyed out and show the umbrella marker instead of the documents dialog.
    expect(umbrellaRow.find('td').classes()).toContain('bg-grey-2');

    const filesCells = rows.map((row) => row.findAll('td')[1]);
    expect(filesCells[2]!.findAllComponents(FilesDialog)).toHaveLength(0);
    expect(filesCells[2]!.find('.q-icon').exists()).toBe(true);
    expect(filesCells[0]!.findAllComponents(FilesDialog)).toHaveLength(1);
    expect(filesCells[1]!.findAllComponents(FilesDialog)).toHaveLength(1);

    // The name cells carry no marker.
    const umbrellaNameCell = umbrellaRow.findAll('td').find((td) => td.text() === 'Umbrella A');
    expect(umbrellaNameCell?.find('.q-icon').exists()).toBe(false);
  });

  it('keeps a flagged, non-umbrella place orange instead of grey', async () => {
    const wrapper = mount(ProjectPlacesTable, {
      props: {
        projectPlaces: [projectPlace(makePlace({ id: 2, name: 'Hospital B', is_flagged: true }))],
      },
      global,
    });
    await flushPromises();

    expect(wrapper.find('tbody tr').find('td').classes()).toContain('bg-orange-1');
  });
});
