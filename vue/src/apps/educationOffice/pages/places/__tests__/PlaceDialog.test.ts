import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar, QIcon, QToggle } from 'quasar';

import PlaceDialog from '../PlaceDialog.vue';
import { iconFlag, iconFlagOutline } from '@/icons';
import { useStore } from '../../../store.js';
import messages from '@/locales';
import { api } from '@/axios.ts';
import { notify } from '@/notify';

vi.mock('@/axios.ts', () => ({
  api: {
    get: vi.fn().mockResolvedValue({ data: [] }),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock('@/notify', () => ({
  notify: { success: vi.fn(), apiError: vi.fn(), warning: vi.fn(), info: vi.fn() },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: { en: messages.en },
});

const PlaceOptionSelectStub = {
  props: ['label', 'placeTypes'],
  template: '<div class="place-option-select-stub" />',
};

const PlaceBoxStub = {
  props: ['place', 'showName', 'title'],
  template: '<div data-test="place-box" :data-show-name="String(showName)" :data-title="title" />',
};

const InfoSheetViewStub = {
  props: ['data', 'form'],
  template: '<div data-test="info-sheet-view" />',
};

const AddressCardsStub = {
  props: ['apiEndpoint', 'inDialog'],
  template: '<div />',
};

const PhoneNumbersViewStub = {
  props: ['apiEndpoint', 'inDialog'],
  template: '<div />',
};

const global = {
  plugins: [i18n, Quasar],
  stubs: {
    FullDialog: { template: '<div><slot name="menu" /><slot name="page" /><slot name="footer" /></div>' },
    DialogFooter: { template: '<div><slot name="left" /><slot /></div>' },
    FormBtn: { props: ['label'], emits: ['click'], template: '<button @click="$emit(\'click\')">{{ label }}</button>' },
    PlaceOptionSelect: PlaceOptionSelectStub,
    PlaceBox: PlaceBoxStub,
    DisciplineSelect: true,
    EmailsView: true,
    RemarksView: true,
    PlaceContacts: true,
    InfoSheetView: InfoSheetViewStub,
    AddressCards: AddressCardsStub,
    PhoneNumbersView: PhoneNumbersViewStub,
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
      rel_addresses: '/api/v1/rel/34/10/addresses/',
      rel_phone_numbers: '/api/v1/rel/34/10/phone_numbers/',
      rel_remarks: '',
      info_sheet: {},
    },
  } as unknown as ProjectPlace;
}

function seedStore(customForm: CustomFormDefinition | null = null) {
  const store = useStore();
  store.education = {
    id: 1,
    rel_places: '/api/v1/educations/1/places/',
    place_locations: [{ id: 1, name: 'Ghent' }],
    place_types: [{ id: 2, name: 'Hospital' }],
    disciplines: [],
    configuration: { places: { form: customForm } },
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

  it('saves a place that is not in the education places list without breaking the project place save', async () => {
    const store = seedStore();
    const projectPlace = {
      ...makeProjectPlace(null),
      self: '/api/v1/projects/1/places/100/',
    } as ProjectPlace;
    // A place created in this session can be missing from the education places list.
    store.educationPlaces = [];

    vi.mocked(api.get).mockResolvedValue({ data: [] } as never);
    vi.mocked(api.put)
      .mockResolvedValueOnce({ data: { ...projectPlace.place, name: 'Renamed place' } } as never)
      .mockResolvedValueOnce({ data: projectPlace } as never);

    const wrapper = mount(PlaceDialog, { props: { obj: projectPlace }, global });
    await flushPromises();

    await wrapper
      .findAll('button')
      .find((button) => button.text() === 'Save place')!
      .trigger('click');
    await flushPromises();

    // Both the place and the project place are saved, and the success message shows.
    expect(vi.mocked(api.put)).toHaveBeenCalledTimes(2);
    expect(vi.mocked(notify.success)).toHaveBeenCalled();
    expect(store.educationPlaces).toHaveLength(0);
  });

  it('shows no umbrella note for a place without an umbrella', async () => {
    seedStore();

    const wrapper = mount(PlaceDialog, { props: { obj: makeProjectPlace(null) }, global });
    await flushPromises();

    expect(wrapper.text()).not.toContain('This place is part of an umbrella place');
    expect(wrapper.find('[data-test="place-box"]').exists()).toBe(true);
  });

  it('updates the education place in the store when the place is saved', async () => {
    const store = seedStore();
    const projectPlace = makeProjectPlace(null);
    const place = { ...projectPlace.place, children: [], addresses: [] } as Place;
    store.educationPlaces = [place];

    vi.mocked(api.get).mockResolvedValue({ data: [place] } as never);
    vi.mocked(api.put).mockResolvedValue({ data: { ...place, name: 'Renamed place' } } as never);

    const wrapper = mount(PlaceDialog, { props: { obj: projectPlace }, global });
    await flushPromises();
    const getCallsBefore = vi.mocked(api.get).mock.calls.length;

    await wrapper
      .findAll('button')
      .find((button) => button.text() === 'Save place')!
      .trigger('click');
    await flushPromises();

    expect(store.educationPlaces[0].name).toBe('Renamed place');
    // No refetch: the umbrella member rows stay and pick up the new name from the store.
    expect(vi.mocked(api.get).mock.calls).toHaveLength(getCallsBefore);
  });

  it('shows the stored info sheet read-only next to the address and phone editors', async () => {
    const form = { fieldsets: [] } as unknown as CustomFormDefinition;
    seedStore(form);
    const projectPlace = makeProjectPlace(null);
    projectPlace.place.info_sheet = { voorkennis: 'iets' };

    const wrapper = mount(PlaceDialog, { props: { obj: projectPlace }, global });
    await flushPromises();

    const infoSheetTab = () => wrapper.findAll('.q-item').find((node) => node.text() === 'Info sheet');
    expect(infoSheetTab()).toBeDefined();

    await infoSheetTab()!.trigger('click');
    await flushPromises();

    const infoSheet = wrapper.findComponent(InfoSheetViewStub);
    expect(infoSheet.exists()).toBe(true);
    expect(infoSheet.props('form')).toEqual(form);
    expect(infoSheet.props('data')).toEqual({ voorkennis: 'iets' });

    // The education office cannot change the sheet, but it still manages the contact details.
    const addresses = wrapper.findAllComponents(AddressCardsStub);
    const phones = wrapper.findAllComponents(PhoneNumbersViewStub);
    expect(addresses).toHaveLength(1);
    expect(phones).toHaveLength(1);
    expect(addresses[0].props('apiEndpoint')).toBe('/api/v1/rel/34/10/addresses/');
    expect(phones[0].props('apiEndpoint')).toBe('/api/v1/rel/34/10/phone_numbers/');

    // Switching to the contacts tab must not mount a second set of editors.
    await wrapper
      .findAll('.q-item')
      .find((node) => node.text() === 'Contacts')!
      .trigger('click');
    await flushPromises();
    expect(wrapper.findAllComponents(AddressCardsStub)).toHaveLength(0);
    expect(wrapper.findAllComponents(PhoneNumbersViewStub)).toHaveLength(0);

    await infoSheetTab()!.trigger('click');
    await flushPromises();
    expect(wrapper.findAllComponents(AddressCardsStub)).toHaveLength(1);
    expect(wrapper.findAllComponents(PhoneNumbersViewStub)).toHaveLength(1);
  });

  it('offers no info sheet entry without a place form and keeps the contact details reachable', async () => {
    seedStore(null);

    const wrapper = mount(PlaceDialog, { props: { obj: makeProjectPlace(null) }, global });
    await flushPromises();

    expect(wrapper.findAll('.q-item').find((node) => node.text() === 'Info sheet')).toBeUndefined();
    expect(wrapper.find('[data-test="info-sheet-view"]').exists()).toBe(false);

    const contactsTab = wrapper.findAll('.q-item').find((node) => node.text() === 'Contacts');
    expect(contactsTab).toBeDefined();

    await contactsTab!.trigger('click');
    await flushPromises();

    expect(wrapper.findAllComponents(AddressCardsStub)).toHaveLength(1);
    expect(wrapper.findAllComponents(PhoneNumbersViewStub)).toHaveLength(1);
  });
});
