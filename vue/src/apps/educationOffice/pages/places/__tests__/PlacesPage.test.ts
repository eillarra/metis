import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';

import PlacesPage from '../PlacesPage.vue';
import { useStore } from '../../../store.js';
import messages from '@/locales';
import { api } from '@/axios.ts';

vi.mock('@/axios.ts', () => ({
  api: {
    get: vi.fn().mockResolvedValue({ data: [] }),
    post: vi.fn(),
  },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages,
});

const ProjectPlacesTableStub = {
  props: ['projectPlaces', 'loading'],
  template: `<div data-test="places-table">
    <div v-if="loading" data-test="places-loading" />
    <span>{{ projectPlaces.map((row) => row.place.name).join(",") }}</span>
  </div>`,
};

const global = {
  plugins: [i18n, Quasar],
  stubs: {
    ProjectPlacesTable: ProjectPlacesTableStub,
    PeriodSelect: true,
    PlaceOptionSelect: true,
  },
};

describe('PlacesPage', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  it('keeps the table and its loading state visible until both place lists have arrived', async () => {
    const store = useStore();
    store.education = {
      id: 1,
      rel_places: '/api/v1/educations/1/places/',
      place_locations: [],
      place_types: [],
    } as unknown as Education;
    store.projects = [{ id: 1, name: 'Project', periods: [] } as unknown as Project];
    store.selectedProjectId = 1;

    // An umbrella without member places has no project place of its own: only the
    // store row can show it, so it must not appear in a separate second step.
    const umbrella = {
      id: 10,
      name: 'Umbrella X',
      code: 'UMB-X',
      is_umbrella: true,
      parent: null,
      type: 1,
      tags: [],
      contacts: [],
      children: [],
    };
    vi.mocked(api.get).mockImplementation((url?: string) => {
      const path = url ?? '';
      if (path.includes('educations/1/places')) {
        return Promise.resolve({ data: [umbrella] });
      }
      return Promise.resolve({ data: [] });
    });

    const wrapper = mount(PlacesPage, { global });

    // The search bar and the loading state stay visible, but the rows wait for both lists,
    // so the umbrella rows do not pop in after the project places.
    expect(store.placesReady).toBe(false);
    expect(wrapper.find('[data-test="places-table"]').exists()).toBe(true);
    expect(wrapper.find('[data-test="places-loading"]').exists()).toBe(true);
    expect(wrapper.find('[data-test="places-table"]').text()).not.toContain('Umbrella X');

    await flushPromises();

    expect(store.placesReady).toBe(true);
    expect(wrapper.find('[data-test="places-loading"]').exists()).toBe(false);
    expect(wrapper.find('[data-test="places-table"]').text()).toContain('Umbrella X');
  });
});
