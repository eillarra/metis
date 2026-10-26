import { describe, it, expect } from 'vitest';
import { mount } from '@vue/test-utils';
import { Quasar } from 'quasar';

import PlaceOptionSelect from '../PlaceOptionSelect.vue';

const mountComponent = (props: Record<string, unknown>) =>
  mount(PlaceOptionSelect, {
    global: {
      plugins: [Quasar],
    },
    props,
  });

describe('PlaceOptionSelect.vue', () => {
  it('offers the place types', () => {
    const wrapper = mountComponent({
      label: 'Place type',
      placeTypes: [{ id: 3, name: 'Hospital' }] as PlaceType[],
    });

    const options = wrapper.findComponent({ name: 'QSelect' }).props('options') as {
      label: string;
      value: number;
    }[];

    expect(options).toEqual([{ label: 'Hospital', value: 3 }]);
  });
});
