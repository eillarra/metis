import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { Quasar } from 'quasar';

import PhoneNumbersView from '../PhoneNumbersView.vue';

vi.mock('vue-i18n', () => ({
  useI18n: () => ({ t: (key: string) => key }),
}));

const apiGet = vi.hoisted(() => vi.fn());

vi.mock('@/axios', () => ({
  api: { get: apiGet, post: vi.fn(), delete: vi.fn() },
}));

vi.mock('@/dialog', () => ({
  confirm: vi.fn(),
}));

vi.mock('@/notify', () => ({
  notify: { success: vi.fn() },
}));

function mountComponent() {
  return mount(PhoneNumbersView, {
    global: {
      plugins: [Quasar],
      mocks: { $t: (key: string) => key },
    },
    props: { apiEndpoint: '/api/v1/places/1/phone_numbers/' },
  });
}

function failedRequest() {
  // Simulate a rejected request without leaving an unhandled rejection in the test runner.
  // The component intentionally does not catch the error in production.
  return { then: () => ({ finally: (callback: () => void) => callback() }) };
}

describe('PhoneNumbersView', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('emits the phone number list when loading succeeds', async () => {
    const phoneNumbers = [{ id: 1, number: '123', type: 'landline' }];
    apiGet.mockResolvedValue({ data: phoneNumbers });

    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.emitted('update:phoneNumbers')?.[0]).toEqual([phoneNumbers]);
  });

  it('does not emit a phone number list and stops loading when loading fails', async () => {
    apiGet.mockReturnValue(failedRequest());

    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.emitted('update:phoneNumbers')).toBeUndefined();
    expect(wrapper.find('.q-spinner').exists()).toBe(false);
  });
});
