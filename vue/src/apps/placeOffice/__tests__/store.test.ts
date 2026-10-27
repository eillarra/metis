import { beforeEach, describe, expect, it, vi } from 'vitest';
import { createPinia, setActivePinia } from 'pinia';

import { useStore } from '../store';

vi.mock('@/axios', () => ({
  api: { get: vi.fn() },
}));

describe('placeOffice store', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it('reports whether the place has phone numbers', () => {
    const store = useStore();

    store.place = { phone_numbers: [], addresses: [] } as unknown as Place;
    expect(store.placeHasPhoneNumbers).toBe(false);

    store.place = { phone_numbers: [{ id: 1, number: '123' }], addresses: [] } as unknown as Place;
    expect(store.placeHasPhoneNumbers).toBe(true);
  });

  it('reports whether the place has addresses', () => {
    const store = useStore();

    store.place = { phone_numbers: [], addresses: [] } as unknown as Place;
    expect(store.placeHasAddresses).toBe(false);

    store.place = { phone_numbers: [], addresses: [{ id: 1, address: 'Street 1' }] } as unknown as Place;
    expect(store.placeHasAddresses).toBe(true);
  });
});
