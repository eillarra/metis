import { describe, it, expect } from 'vitest';
import { mount } from '@vue/test-utils';

import MarkedDiv from '../MarkedDiv.vue';

describe('MarkedDiv.vue', () => {
  it('opens links in the rendered text in a new window', () => {
    const wrapper = mount(MarkedDiv, { props: { text: '[PDF](https://example.com/file.pdf)' } });

    const link = wrapper.find('a');

    expect(link.attributes('href')).toBe('https://example.com/file.pdf');
    expect(link.attributes('target')).toBe('_blank');
    expect(link.attributes('rel')).toBe('noopener noreferrer');
  });
});
