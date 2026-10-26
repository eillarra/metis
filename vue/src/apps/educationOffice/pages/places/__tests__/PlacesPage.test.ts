import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';

import PlacesPage from '../PlacesPage.vue';
import { useStore } from '../../../store.js';
import messages from '@/locales';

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
  props: ['projectPlaces'],
  template: '<div data-test="places-table" />',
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

  it('renders the places table while the place lists are still loading', async () => {
    const store = useStore();
    store.projects = [{ id: 1, name: 'Project', periods: [] } as unknown as Project];
    store.selectedProjectId = 1;

    const wrapper = mount(PlacesPage, { global });

    // The table mounts before educationPlaces/projectPlaces arrive, so DataTable shows
    // its loading state instead of the page staying blank.
    expect(store.placesReady).toBe(false);
    expect(wrapper.find('[data-test="places-table"]').exists()).toBe(true);

    await flushPromises();
  });
});
