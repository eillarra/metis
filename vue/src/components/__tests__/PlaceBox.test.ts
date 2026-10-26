import { describe, expect, it } from 'vitest';
import { mount } from '@vue/test-utils';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';

import PlaceBox from '../PlaceBox.vue';

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      place: 'Place | Places',
      address: 'Address | Addresses',
      field: { phone_number: 'Phone number | Phone numbers' },
      phone_type: { mobile: 'Mobile', landline: 'Landline' },
    },
  },
});

const place = {
  id: 10,
  name: 'Hospital A',
  addresses: [
    {
      id: 1,
      address: 'Main street 1',
      postcode: '9000',
      city: 'Ghent',
      mapbox_feature: { center: [3.7, 51.0] },
    },
  ],
  phone_numbers: [{ id: 1, number: '+32 9 123 45 67', type: 'mobile' }],
} as unknown as Place;

describe('PlaceBox', () => {
  it('shows the place with its address and phone numbers in the shared side box', () => {
    const wrapper = mount(PlaceBox, {
      props: { place },
      global: { plugins: [i18n, Quasar] },
    });

    expect(wrapper.find('.metis__info-box').exists()).toBe(true);
    expect(wrapper.text()).toContain('Hospital A');
    expect(wrapper.text()).toContain('Main street 1');
    expect(wrapper.text()).toContain('9000 Ghent');
    expect(wrapper.text()).toContain('+32 9 123 45 67');
    expect(wrapper.text()).toContain('mobile');
    expect(wrapper.find('a[target="_blank"]').exists()).toBe(true);
  });

  it('can hide the place name and use a contact title', () => {
    const wrapper = mount(PlaceBox, {
      props: { place, showName: false, title: 'Contact' },
      global: { plugins: [i18n, Quasar] },
    });

    expect(wrapper.text()).toContain('Contact');
    expect(wrapper.text()).not.toContain('Hospital A');
  });

  it('omits the sections when the place has no address or phone number', () => {
    const wrapper = mount(PlaceBox, {
      props: { place: { ...place, addresses: [], phone_numbers: [] } as unknown as Place },
      global: { plugins: [i18n, Quasar] },
    });

    expect(wrapper.text()).toContain('Hospital A');
    expect(wrapper.text()).not.toContain('Address');
    expect(wrapper.text()).not.toContain('Phone number');
  });
});
