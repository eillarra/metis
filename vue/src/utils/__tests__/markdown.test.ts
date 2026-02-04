import { describe, it, expect, vi } from 'vitest';
import { render } from '../markdown';
import { marked } from 'marked';

vi.mock('marked', () => ({
  marked: {
    parse: vi.fn((text) => `<p>${text}</p>`),
  },
}));

describe('render', () => {
  it('calls marked.parse', () => {
    render('test');
    expect(marked.parse).toHaveBeenCalledWith('test');
  });

  it('custom return from mock', () => {
    expect(render('hello')).toBe('<p>hello</p>');
  });
});
