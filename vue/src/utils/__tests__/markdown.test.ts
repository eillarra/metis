import { describe, it, expect } from 'vitest';

import { openLinksInNewWindow, render } from '../markdown';

describe('render', () => {
  it('opens rendered links in a new window', () => {
    const html = render('[PDF](/nl/stages/audio/files/p/42/project_place_information.pdf)');

    expect(html).toContain('href="/nl/stages/audio/files/p/42/project_place_information.pdf"');
    expect(html).toContain('target="_blank"');
    expect(html).toContain('rel="noopener noreferrer"');
  });

  it('opens autolinks in a new window', () => {
    const html = render('See https://example.com for more');

    expect(html).toContain('href="https://example.com"');
    expect(html).toContain('target="_blank"');
    expect(html).toContain('rel="noopener noreferrer"');
  });

  it('opens raw HTML links in a new window', () => {
    const html = render('<a href="https://example.com/raw">raw</a>');

    expect(html).toContain('href="https://example.com/raw"');
    expect(html).toContain('target="_blank"');
    expect(html).toContain('rel="noopener noreferrer"');
  });

  it('keeps other Markdown rendering intact', () => {
    expect(render('**bold**')).toContain('<strong>bold</strong>');
  });
});

describe('openLinksInNewWindow', () => {
  it('does not duplicate attributes an anchor already has', () => {
    const html = openLinksInNewWindow('<a href="https://example.com" target="_self" rel="external">x</a>');

    expect(html.match(/target=/g)).toHaveLength(1);
    expect(html.match(/rel=/g)).toHaveLength(1);
    expect(html).toContain('target="_self"');
    expect(html).toContain('rel="external"');
  });
});
