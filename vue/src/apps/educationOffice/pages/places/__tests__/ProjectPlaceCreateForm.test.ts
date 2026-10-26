import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';

import ProjectPlaceCreateForm from '../ProjectPlaceCreateForm.vue';
import ApiAutocomplete from '@/components/forms/ApiAutocomplete.vue';
import DisciplineSelect from '@/components/forms/DisciplineSelect.vue';
import { useStore } from '../../../store.js';
import { api } from '@/axios.ts';

vi.mock('@/axios.ts', () => ({
  api: { get: vi.fn().mockResolvedValue({ data: [] }), post: vi.fn() },
}));

vi.mock('@/notify', () => ({
  notify: { success: vi.fn(), apiError: vi.fn() },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      place: 'Place | Places',
      place_type: 'Place type',
      umbrella_place: 'Umbrella place',
      field: { name: 'Name', code: 'Code' },
      discipline: 'Discipline | Disciplines',
      form: {
        add_to_project: 'Add to project',
        skip: 'Skip',
        back: 'Back',
        place: {
          create: {
            add_existing: 'Add an existing place',
            search: 'Search a place by name.',
            new_place: 'Add a new place',
            new: 'New place',
            success: 'Place added to the project',
          },
        },
      },
    },
  },
});

const global = {
  plugins: [i18n, Quasar],
  stubs: {
    DialogForm: { template: '<div><slot name="page" /><slot name="footer" /></div>' },
    DialogFooter: { template: '<div><slot name="left" /><slot /></div>' },
  },
};

function seedStore() {
  const store = useStore();
  store.education = {
    id: 1,
    rel_places: '/api/v1/educations/1/places/',
    place_locations: [],
    place_types: [{ id: 5, name: 'Hospital' }],
    disciplines: [],
  } as unknown as Education;
  store.projects = [{ id: 1, rel_places: '/api/v1/projects/1/places/', periods: [] } as unknown as Project];
  store.selectedProjectId = 1;
  return store;
}

describe('ProjectPlaceCreateForm', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  it('captions a place with its type, the umbrella label or a dash', async () => {
    seedStore();

    const wrapper = mount(ProjectPlaceCreateForm, { global });
    await flushPromises();

    const mapper = wrapper.findComponent(ApiAutocomplete).props('mapper') as (
      data: ApiObject[],
    ) => QuasarAutocompleteOption[];
    const options = mapper([
      { id: 7, name: 'Place G', code: 'G', type: 5, is_umbrella: false },
      { id: 8, name: 'Place H', code: 'H', type: null, is_umbrella: false },
      { id: 9, name: 'Umbrella', code: 'U', type: null, is_umbrella: true },
    ]);

    // The API only knows the place type id, so the caption must not print "undefined".
    expect(options[0].caption).toBe('Hospital');
    expect(options[1].caption).toBe('-');
    expect(options[2].caption).toBe('Umbrella place');
  });

  it('adds a newly created place to the education places in the store', async () => {
    const store = seedStore();
    const newPlace = {
      id: 42,
      name: 'New place',
      code: 'NEW',
      is_umbrella: false,
      parent: null,
      children: [],
      tags: [],
      contacts: [],
      addresses: [],
      type: null,
      location: null,
    } as unknown as Place;
    const projectPlace = {
      id: 500,
      self: '/api/v1/projects/1/places/500/',
      place: newPlace,
      disciplines: [1],
      availability_set: [],
    } as unknown as ProjectPlace;
    vi.mocked(api.post)
      .mockResolvedValueOnce({ data: newPlace } as never)
      .mockResolvedValueOnce({ data: projectPlace } as never);

    const wrapper = mount(ProjectPlaceCreateForm, { global });
    await flushPromises();

    await wrapper
      .findAll('button')
      .find((button) => button.text() === 'Skip')!
      .trigger('click');
    await flushPromises();

    const inputs = wrapper.findAll('input');
    await inputs[0]!.setValue('New place');
    await inputs[1]!.setValue('NEW');
    wrapper.findComponent(DisciplineSelect).vm.$emit('update:modelValue', [1]);
    await flushPromises();

    const addButtons = wrapper.findAll('button').filter((button) => button.text() === 'Add to project');
    await addButtons[addButtons.length - 1]!.trigger('click');
    await flushPromises();

    expect(vi.mocked(api.post)).toHaveBeenCalledTimes(2);
    expect(store.educationPlaces.map((place) => place.id)).toContain(42);
  });
});
