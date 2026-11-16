import { describe, it, expect } from 'vitest';
import { mount } from '@vue/test-utils';

import MarkdownToastEditor from '../MarkdownToastEditor.vue';

function mountEditor(modelValue: string) {
  return mount(MarkdownToastEditor, {
    props: { modelValue },
    attachTo: document.body,
  });
}

function findPreviewLink(wrapper: ReturnType<typeof mountEditor>) {
  return wrapper.find('.toastui-editor-md-preview a');
}

describe('MarkdownToastEditor.vue', () => {
  it('opens links in the preview pane in a new window', () => {
    const wrapper = mountEditor('[PDF](https://example.com/file.pdf)');

    const link = findPreviewLink(wrapper);

    expect(link.attributes('href')).toBe('https://example.com/file.pdf');
    expect(link.attributes('target')).toBe('_blank');
    expect(link.attributes('rel')).toBe('noopener noreferrer');

    wrapper.unmount();
  });

  it('opens raw HTML links in the preview pane in a new window', () => {
    const wrapper = mountEditor('<a href="https://example.com/raw">raw</a>');

    const link = findPreviewLink(wrapper);

    expect(link.attributes('href')).toBe('https://example.com/raw');
    expect(link.attributes('target')).toBe('_blank');
    expect(link.attributes('rel')).toBe('noopener noreferrer');

    wrapper.unmount();
  });
});
