import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';

import PlaceContacts from '../PlaceContacts.vue';

vi.mock('@/axios.ts', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), delete: vi.fn() },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      contact: 'Contact | Contacts',
      mentor: 'Mentor | Mentors',
      admin: 'Admin | Admins',
      field: { name: 'Name', email: 'Email', last_login: 'Last login' },
    },
  },
});

const DataTableStub = {
  props: ['columns', 'rows', 'formProps', 'createFormProps'],
  template: '<div />',
};

const global = {
  plugins: [i18n, Quasar],
  stubs: { DataTable: DataTableStub },
};

function makeProjectPlace(place: Place): ProjectPlace {
  return { place } as unknown as ProjectPlace;
}

function makePlace(overrides: Partial<Place> = {}): Place {
  return {
    id: 10,
    name: 'Umbrella',
    code: 'UMB',
    is_umbrella: true,
    parent: null,
    children: [],
    contacts: [],
    tags: [],
    ...overrides,
  } as unknown as Place;
}

describe('PlaceContacts', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  it('shows only the admin column for an umbrella place', async () => {
    const wrapper = mount(PlaceContacts, {
      props: { obj: makeProjectPlace(makePlace()), adminOnly: true },
      global,
    });
    await flushPromises();

    const table = wrapper.findComponent(DataTableStub);
    const columns = table.props('columns') as { name: string }[];

    expect(columns.map((column) => column.name)).toContain('is_admin');
    expect(columns.map((column) => column.name)).not.toContain('is_mentor');
    expect(table.props('formProps')).toEqual({ adminOnly: true });
    expect(table.props('createFormProps')).toEqual({ adminOnly: true });
  });

  it('keeps the mentor column for a regular place', async () => {
    const wrapper = mount(PlaceContacts, {
      props: { obj: makeProjectPlace(makePlace({ id: 20, is_umbrella: false })) },
      global,
    });
    await flushPromises();

    const table = wrapper.findComponent(DataTableStub);
    const columns = table.props('columns') as { name: string }[];

    expect(columns.map((column) => column.name)).toContain('is_mentor');
    expect(table.props('formProps')).toEqual({ adminOnly: false });
  });

  it('derives the admin-only mode from the umbrella place when no prop is given', async () => {
    const wrapper = mount(PlaceContacts, {
      props: { obj: makeProjectPlace(makePlace()) },
      global,
    });
    await flushPromises();

    const table = wrapper.findComponent(DataTableStub);
    const columns = table.props('columns') as { name: string }[];

    expect(columns.map((column) => column.name)).not.toContain('is_mentor');
  });
});
