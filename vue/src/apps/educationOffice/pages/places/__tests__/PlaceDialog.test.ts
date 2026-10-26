import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar, QIcon, QToggle } from 'quasar';

import PlaceDialog from '../PlaceDialog.vue';
import { iconFlag, iconFlagOutline } from '@/icons';
import { useStore } from '../../../store.js';
import messages from '@/locales';

vi.mock('@/axios.ts', () => ({
  api: {
    get: vi.fn().mockResolvedValue({ data: [] }),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages,
});

const PlaceOptionSelectStub = {
  props: ['label', 'placeTypes'],
  template: '<div class="place-option-select-stub" />',
};

const PlaceBoxStub = {
  props: ['place', 'showName', 'title'],
  template: '<div data-test="place-box" :data-show-name="String(showName)" :data-title="title" />',
};

const global = {
  plugins: [i18n, Quasar],
  stubs: {
    FullDialog: { template: '<div><slot name="menu" /><slot name="page" /><slot name="footer" /></div>' },
    DialogFooter: { template: '<div><slot name="left" /><slot /></div>' },
    FormBtn: { props: ['label'], emits: ['click'], template: '<button>{{ label }}</button>' },
    PlaceOptionSelect: PlaceOptionSelectStub,
    PlaceBox: PlaceBoxStub,
    DisciplineSelect: true,
    EmailsView: true,
    RemarksView: true,
    PlaceContacts: true,
    EmbeddedForm: true,
    AddressCards: true,
    PhoneNumbersView: true,
  },
};

function makeProjectPlace(parentName: string | null): ProjectPlace {
  return {
    self: null,
    disciplines: [],
    availability_set: [],
    place: {
      id: 10,
      name: 'Place C',
      code: 'C',
      parent: parentName ? 5 : null,
      parent_name: parentName,
      is_umbrella: false,
      location: 1,
      type: 2,
      default_language: 'nl',
      is_flagged: false,
      tags: [],
      contacts: [],
      addresses: [],
      phone_numbers: [],
      rel_remarks: '',
      info_sheet: {},
    },
  } as unknown as ProjectPlace;
}

function seedStore() {
  const store = useStore();
  store.education = {
    place_locations: [{ id: 1, name: 'Ghent' }],
    place_types: [{ id: 2, name: 'Hospital' }],
    disciplines: [],
    configuration: { places: { form: null } },
  } as unknown as Education;
  return store;
}

describe('PlaceDialog', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  it('shows the umbrella as a note instead of an umbrella selector', async () => {
    seedStore();

    const wrapper = mount(PlaceDialog, { props: { obj: makeProjectPlace('Umbrella A') }, global });
    await flushPromises();

    expect(wrapper.text()).toContain('This place is part of an umbrella place: Umbrella A');
    expect(wrapper.find('strong').text()).toBe('Umbrella A');
    expect(wrapper.find('[data-test="place-box"]').exists()).toBe(true);
    expect(wrapper.find('[data-test="place-box"]').attributes('data-show-name')).toBe('false');
    expect(wrapper.find('[data-test="place-box"]').attributes('data-title')).toBe('Contact');
    expect(wrapper.html().indexOf('place-box')).toBeLessThan(
      wrapper.html().indexOf('This place is part of an umbrella place'),
    );

    expect(wrapper.find('[data-test="flag-box"]').text()).toContain('Valid place');
    expect(wrapper.find('[data-test="flag-box"]').findComponent(QIcon).props('name')).toBe(iconFlagOutline);
    expect(wrapper.find('[data-test="flag-box"]').findComponent(QIcon).props('color')).toBe('ugent');

    wrapper.findComponent(QToggle).vm.$emit('update:modelValue', true);
    await flushPromises();

    expect(wrapper.find('[data-test="flag-box"]').text()).toContain('Flagged as problematic');
    expect(wrapper.find('[data-test="flag-box"]').classes()).toContain('bg-orange-1');
    expect(wrapper.find('[data-test="flag-box"]').findComponent(QIcon).props('name')).toBe(iconFlag);
    expect(wrapper.find('[data-test="flag-box"]').findComponent(QIcon).props('color')).toBe('orange');
    // Only the location and type selectors remain.
    expect(wrapper.findAll('.place-option-select-stub')).toHaveLength(2);
  });

  it('shows no umbrella note for a place without an umbrella', async () => {
    seedStore();

    const wrapper = mount(PlaceDialog, { props: { obj: makeProjectPlace(null) }, global });
    await flushPromises();

    expect(wrapper.text()).not.toContain('This place is part of an umbrella place');
    expect(wrapper.find('[data-test="place-box"]').exists()).toBe(true);
  });
});
