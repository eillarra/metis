import { beforeEach, describe, expect, it, vi } from 'vitest';
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { nextTick } from 'vue';

import InfoSheetPage from '../InfoSheetPage.vue';
import { useStore } from '../../store';

vi.mock('vue-i18n', () => ({
  useI18n: () => ({ t: (key: string) => key }),
}));

vi.mock('@/axios.ts', () => ({
  api: { post: vi.fn().mockResolvedValue({ data: {} }) },
}));
vi.mock('@/notify', () => ({
  notify: { success: vi.fn() },
}));

const EmbeddedFormStub = {
  name: 'EmbeddedForm',
  props: ['modelValue', 'formDefinition'],
  emits: ['update:modelValue', 'update:is-valid'],
  template: '<div />',
};

const AddressCardsStub = {
  name: 'AddressCards',
  props: ['apiEndpoint', 'inDialog'],
  emits: ['update:addresses'],
  template: '<div />',
};

const PhoneNumbersViewStub = {
  name: 'PhoneNumbersView',
  props: ['apiEndpoint', 'inDialog'],
  emits: ['update:phoneNumbers'],
  template: '<div />',
};

const FormBtnStub = {
  name: 'FormBtn',
  props: ['disable', 'loading', 'label'],
  template: '<button />',
};

function mountPage() {
  return mount(InfoSheetPage, {
    global: {
      mocks: { $t: (key: string) => key },
      stubs: {
        EmbeddedForm: EmbeddedFormStub,
        AddressCards: AddressCardsStub,
        PhoneNumbersView: PhoneNumbersViewStub,
        FormBtn: FormBtnStub,
      },
    },
  });
}

function seedPlace(overrides: Partial<Place> = {}) {
  const store = useStore();

  store.education = {
    configuration: { places: { form: { fieldsets: [] } } },
  } as unknown as EducationTiny;
  store.place = {
    rel_addresses: '/api/v1/places/1/addresses/',
    rel_phone_numbers: '/api/v1/places/1/phone_numbers/',
    addresses: [],
    phone_numbers: [],
    info_sheet: {},
    ...overrides,
  } as unknown as Place;
  store.questionings = [];
}

describe('placeOffice InfoSheetPage', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it('initialises the save gate from the place payload', () => {
    seedPlace({
      addresses: [{ id: 1 } as Address],
      phone_numbers: [{ id: 1 } as PhoneNumber],
    });

    const wrapper = mountPage();

    expect(wrapper.findComponent(FormBtnStub).props('disable')).toBe(false);
    expect(wrapper.text()).not.toContain('form.address.required_for_info_sheet');
    expect(wrapper.text()).not.toContain('form.phone_number.required_for_info_sheet');
  });

  it('blocks saving until both a phone number and an address exist', async () => {
    seedPlace();

    const wrapper = mountPage();
    const form = wrapper.findComponent(EmbeddedFormStub);
    const addresses = wrapper.findComponent(AddressCardsStub);
    const phones = wrapper.findComponent(PhoneNumbersViewStub);
    const button = wrapper.findComponent(FormBtnStub);

    expect(button.props('disable')).toBe(true);
    expect(wrapper.text()).toContain('form.phone_number.required_for_info_sheet');
    expect(wrapper.text()).toContain('form.address.required_for_info_sheet');

    const phoneNumbers = [{ id: 1, number: '123' } as PhoneNumber];
    const addressList = [{ id: 1, address: 'Street 1' } as Address];

    phones.vm.$emit('update:phoneNumbers', phoneNumbers);
    addresses.vm.$emit('update:addresses', addressList);
    await nextTick();

    expect(button.props('disable')).toBe(false);
    expect(wrapper.text()).not.toContain('form.phone_number.required_for_info_sheet');
    expect(wrapper.text()).not.toContain('form.address.required_for_info_sheet');
    expect(useStore().place?.phone_numbers).toEqual(phoneNumbers);
    expect(useStore().place?.addresses).toEqual(addressList);

    phones.vm.$emit('update:phoneNumbers', []);
    await nextTick();
    expect(button.props('disable')).toBe(true);

    phones.vm.$emit('update:phoneNumbers', phoneNumbers);
    addresses.vm.$emit('update:addresses', []);
    await nextTick();
    expect(button.props('disable')).toBe(true);

    addresses.vm.$emit('update:addresses', addressList);
    form.vm.$emit('update:is-valid', false);
    await nextTick();
    expect(button.props('disable')).toBe(true);
  });
});
