import { describe, it, expect } from 'vitest';
import { mount } from '@vue/test-utils';

import MarkdownToastViewer from '../MarkdownToastViewer.vue';

function mountViewer(sourceText: string) {
  return mount(MarkdownToastViewer, {
    props: { modelValue: '', sourceText },
  });
}

describe('MarkdownToastViewer.vue', () => {
  it('opens rendered links in a new window', () => {
    const wrapper = mountViewer('[PDF](https://example.com/file.pdf)');

    const link = wrapper.find('a');

    expect(link.attributes('href')).toBe('https://example.com/file.pdf');
    expect(link.attributes('target')).toBe('_blank');
    expect(link.attributes('rel')).toBe('noopener noreferrer');
  });

  it('opens raw HTML links in a new window', () => {
    const wrapper = mountViewer('<a href="https://example.com/raw">raw</a>');

    const link = wrapper.find('a');

    expect(link.attributes('href')).toBe('https://example.com/raw');
    expect(link.attributes('target')).toBe('_blank');
    expect(link.attributes('rel')).toBe('noopener noreferrer');
  });

  it('opens links in content that arrives after mount in a new window', async () => {
    const wrapper = mountViewer('');
    await wrapper.setProps({ sourceText: '[PDF](https://example.com/later.pdf)' });

    const link = wrapper.find('a');

    expect(link.attributes('href')).toBe('https://example.com/later.pdf');
    expect(link.attributes('target')).toBe('_blank');
    expect(link.attributes('rel')).toBe('noopener noreferrer');
  });
});
