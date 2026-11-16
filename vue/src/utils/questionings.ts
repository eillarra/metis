export const QUESTIONING_PLACES_PDF_TOKEN = '{{ questioning.get_places_pdf }}';

/**
 * Replace the places-PDF token in a questioning description with its resolved URL.
 *
 * Run this before Markdown rendering: the token contains spaces, so on its own it is
 * not a valid Markdown link destination. Without a URL (e.g. a period-less questioning)
 * the text is left unchanged, so the token stays visible instead of becoming an empty link.
 */
export function replaceQuestioningPlacesPdf(
  text: string | null | undefined,
  placesPdf: string | null | undefined,
): string | null {
  if (!text) return null;
  if (!placesPdf) return text;
  return text.split(QUESTIONING_PLACES_PDF_TOKEN).join(placesPdf);
}
