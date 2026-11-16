import { describe, it, expect } from 'vitest';

import { render } from '../markdown';
import { QUESTIONING_PLACES_PDF_TOKEN, replaceQuestioningPlacesPdf } from '../questionings';

const PLACES_PDF_URL = '/nl/stages/audio/files/p/72/project_place_information.pdf';

describe('replaceQuestioningPlacesPdf', () => {
  it('replaces the token with the resolved URL', () => {
    const text = `[[PDF](${QUESTIONING_PLACES_PDF_TOKEN})]`;

    expect(replaceQuestioningPlacesPdf(text, PLACES_PDF_URL)).toBe(`[[PDF](${PLACES_PDF_URL})]`);
  });

  it('replaces every occurrence', () => {
    const text = `${QUESTIONING_PLACES_PDF_TOKEN} and ${QUESTIONING_PLACES_PDF_TOKEN}`;

    expect(replaceQuestioningPlacesPdf(text, PLACES_PDF_URL)).toBe(`${PLACES_PDF_URL} and ${PLACES_PDF_URL}`);
  });

  it('returns null for an empty description', () => {
    expect(replaceQuestioningPlacesPdf(null, PLACES_PDF_URL)).toBeNull();
    expect(replaceQuestioningPlacesPdf(undefined, PLACES_PDF_URL)).toBeNull();
    expect(replaceQuestioningPlacesPdf('', PLACES_PDF_URL)).toBeNull();
  });

  it('keeps the token when no URL is available', () => {
    const text = `[[PDF](${QUESTIONING_PLACES_PDF_TOKEN})]`;

    expect(replaceQuestioningPlacesPdf(text, null)).toBe(text);
    expect(replaceQuestioningPlacesPdf(text, '')).toBe(text);
  });

  it('does not interpret replacement patterns in the URL', () => {
    expect(replaceQuestioningPlacesPdf(QUESTIONING_PLACES_PDF_TOKEN, '/a/$&/b')).toBe('/a/$&/b');
  });

  it('renders the replaced description as a real Markdown link', () => {
    const text = replaceQuestioningPlacesPdf(`[[PDF](${QUESTIONING_PLACES_PDF_TOKEN})]`, PLACES_PDF_URL);

    const html = render(text as string);

    expect(html).toContain(`href="${PLACES_PDF_URL}"`);
  });
});
