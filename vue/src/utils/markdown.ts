import { marked, Renderer, type Tokens } from 'marked';

/** Attributes that make a link open in a separate window without leaking the opener. */
export const EXTERNAL_LINK_ATTRIBUTES = { target: '_blank', rel: 'noopener noreferrer' } as const;

/**
 * Add a blank target and safe rel to every anchor in rendered HTML.
 *
 * Markdown links get their attributes from the renderer below; this also covers
 * raw HTML anchors, which marked and the Toast UI preview pass through untouched.
 * Existing author-supplied attributes are kept.
 */
export function openLinksInNewWindow(html: string): string {
  return html
    .replace(/<a\s(?![^>]*\btarget\s*=)/gi, '<a target="_blank" ')
    .replace(/<a\s(?![^>]*\brel\s*=)/gi, '<a rel="noopener noreferrer" ');
}

/**
 * Renderer that opens every Markdown link in a new window.
 *
 * Rendered Markdown shows up inside forms and preview dialogs; navigating in the
 * current tab would replace the application, so links open separately instead.
 */
class ExternalLinkRenderer extends Renderer {
  override link(token: Tokens.Link): string {
    return super.link(token).replace(/^<a /, '<a target="_blank" rel="noopener noreferrer" ');
  }

  override html(token: Tokens.HTML | Tokens.Tag): string {
    return openLinksInNewWindow(token.text);
  }
}

const renderer = new ExternalLinkRenderer();

function render(text: string): string {
  return marked.parse(text, { renderer, async: false });
}

export { render };
