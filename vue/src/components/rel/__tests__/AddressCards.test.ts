import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { Quasar } from 'quasar';

import AddressCards from '../AddressCards.vue';

vi.mock('vue-i18n', () => ({
  useI18n: () => ({ t: (key: string) => key }),
}));

const apiGet = vi.hoisted(() => vi.fn());

vi.mock('@/axios', () => ({
  api: { get: apiGet, post: vi.fn(), put: vi.fn(), delete: vi.fn() },
  axios: { get: vi.fn() },
}));

vi.mock('@inertiajs/vue3', () => ({
  usePage: () => ({ props: { mapbox_token: 'test-token' } }),
}));

function mountComponent() {
  return mount(AddressCards, {
    global: {
      plugins: [Quasar],
      mocks: { $t: (key: string) => key },
    },
    props: { apiEndpoint: '/api/v1/places/1/addresses/' },
  });
}

function failedRequest() {
  // Simulate a rejected request without leaving an unhandled rejection in the test runner.
  // The component intentionally does not catch the error in production.
  return { then: () => ({ finally: (callback: () => void) => callback() }) };
}

describe('AddressCards', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('emits the empty address list when the place has no addresses', async () => {
    apiGet.mockResolvedValue({ data: [] });

    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.emitted('update:addresses')?.[0]).toEqual([[]]);
  });

  it('emits the address list when the place has addresses', async () => {
    const addresses = [{ id: 1, address: 'Street 1', postcode: '9000', city: 'Ghent' }];
    apiGet.mockResolvedValue({ data: addresses });

    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.emitted('update:addresses')?.[0]).toEqual([addresses]);
  });

  it('does not emit an address list and stops loading when loading fails', async () => {
    apiGet.mockReturnValue(failedRequest());

    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.emitted('update:addresses')).toBeUndefined();
    expect(wrapper.find('.q-spinner').exists()).toBe(false);
  });
});
