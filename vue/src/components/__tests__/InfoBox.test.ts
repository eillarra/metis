import { describe, expect, it } from 'vitest';
import { mount } from '@vue/test-utils';
import { Quasar } from 'quasar';

import InfoBox from '../InfoBox.vue';

describe('InfoBox', () => {
  it('renders the title and the content in the shared side box', () => {
    const wrapper = mount(InfoBox, {
      props: { title: 'Umbrella place' },
      slots: { default: '<p>An umbrella place groups other places.</p>' },
      global: { plugins: [Quasar] },
    });

    expect(wrapper.find('.metis__info-box').exists()).toBe(true);
    expect(wrapper.text()).toContain('Umbrella place');
    expect(wrapper.text()).toContain('An umbrella place groups other places.');
  });

  it('renders without a title', () => {
    const wrapper = mount(InfoBox, {
      slots: { default: '<p>Body</p>' },
      global: { plugins: [Quasar] },
    });

    expect(wrapper.find('h6').exists()).toBe(false);
    expect(wrapper.text()).toContain('Body');
  });
});
