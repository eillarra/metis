import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';

import MemberPlaceCreateForm from '../MemberPlaceCreateForm.vue';
import ApiAutocomplete from '@/components/forms/ApiAutocomplete.vue';
import { useStore } from '../../../store.js';
import { api } from '@/axios.ts';

vi.mock('@/axios.ts', () => ({
  api: { post: vi.fn(), get: vi.fn() },
}));

vi.mock('@/notify', () => ({
  notify: { success: vi.fn(), apiError: vi.fn() },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      add_member_places: 'Add member places',
      member_place: 'Member place | Member places',
      member_places_intro:
        'Member places are the places grouped under this umbrella place. Search a place by name to add it.',
      no_member_places_available: 'No places are available to add.',
      form: { add: 'Add', place: { saved: 'Internship place information saved' } },
    },
  },
});

const global = {
  plugins: [i18n, Quasar],
  stubs: {
    DialogForm: { template: '<div><slot name="page" /><slot name="footer" /></div>' },
    DialogFooter: { template: '<div><slot /></div>' },
  },
};

const umbrella = {
  id: 10,
  name: 'Umbrella',
  code: 'UMB',
  self: '/api/v1/educations/1/places/10/',
  is_umbrella: true,
  parent: null,
  children: [{ id: 12, name: 'Member A', code: 'A' }],
  contacts: [],
  tags: [],
} as unknown as Place;

function seedStore() {
  const store = useStore();
  store.educationPlaces = [
    umbrella,
    {
      id: 11,
      name: 'Free place',
      code: 'F',
      is_umbrella: false,
      parent: null,
      children: [],
      tags: [],
    } as unknown as Place,
    {
      id: 13,
      name: 'Other umbrella',
      code: 'O',
      is_umbrella: true,
      parent: null,
      children: [],
      tags: [],
    } as unknown as Place,
  ];
  return store;
}

describe('MemberPlaceCreateForm', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  it('explains member places in normal-sized text and reuses the place autocomplete', async () => {
    seedStore();

    const wrapper = mount(MemberPlaceCreateForm, { props: { parent: umbrella }, global });
    await flushPromises();

    expect(wrapper.find('p').classes()).toContain('text-body1');
    expect(wrapper.findComponent(ApiAutocomplete).exists()).toBe(true);
  });

  it('captions the place options with their type', async () => {
    const store = seedStore();
    store.education = {
      id: 1,
      rel_places: '/api/v1/educations/1/places/',
      place_types: [{ id: 5, name: 'Hospital' }],
    } as unknown as Education;
    vi.mocked(api.get).mockResolvedValue({ data: store.educationPlaces } as never);

    const wrapper = mount(MemberPlaceCreateForm, { props: { parent: umbrella }, global });
    await flushPromises();

    const mapper = wrapper.findComponent(ApiAutocomplete).props('mapper') as (
      data: ApiObject[],
    ) => QuasarAutocompleteOption[];
    const options = mapper([{ id: 11, name: 'Free place', code: 'F', type: 5, is_umbrella: false }]);

    expect(options[0].caption).toBe('Hospital');
  });

  it('adds the selected places through the store', async () => {
    const store = seedStore();
    const setUmbrellaMembers = vi
      .spyOn(store, 'setUmbrellaMembers')
      .mockResolvedValue({ ...umbrella, children: [] } as unknown as Place);

    const wrapper = mount(MemberPlaceCreateForm, { props: { parent: umbrella }, global });
    await flushPromises();

    wrapper.findComponent(ApiAutocomplete).vm.$emit('update:modelValue', [{ id: 11, name: 'Free place' }]);
    await flushPromises();

    await wrapper
      .findAll('button')
      .find((button) => button.text() === 'Add')!
      .trigger('click');
    await flushPromises();

    expect(setUmbrellaMembers).toHaveBeenCalledWith(umbrella, { add: [11], remove: [] });
    expect(wrapper.emitted('create:obj')).toHaveLength(1);
  });

  it('says so when no place can be added', async () => {
    const store = seedStore();
    store.educationPlaces = [umbrella];

    const wrapper = mount(MemberPlaceCreateForm, { props: { parent: umbrella }, global });
    await flushPromises();

    expect(wrapper.text()).toContain('No places are available to add.');
  });
});
