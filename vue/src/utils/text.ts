/**
 * Normalizes text for searching by removing accents and special characters.
 *
 * This function is particularly useful for implementing accent-insensitive search.
 * It converts characters like 'é', 'ñ', 'ü' to their base forms ('e', 'n', 'u'),
 * making searches more user-friendly for international names and terms.
 *
 * @param text - The text to normalize
 * @returns The normalized text in lowercase, suitable for comparison
 *
 * @example
 * normalizeForSearch("Iñaki García") // "inaki garcia"
 * normalizeForSearch("José María") // "jose maria"
 * normalizeForSearch("Zürich") // "zurich"
 */
export function normalizeForSearch(text: string): string {
  if (!text) return '';

  return text
    .normalize('NFKD') // Decompose combined characters (e.g., 'é' -> 'e' + '´') and compatibility (e.g. 'ﬃ' -> 'ffi')
    .replace(/[\u0300-\u036f]/g, '') // Remove diacritical marks
    .replace(/ł/g, 'l')
    .replace(/ø/g, 'o')
    .replace(/đ/g, 'd')
    .replace(/ß/g, 'ss')
    .replace(/æ/g, 'ae')
    .replace(/œ/g, 'oe')
    .toLowerCase()
    .trim();
}

/**
 * Check if a search query matches text, ignoring case and diacritics.
 *
 * @param text - The text to search in
 * @param query - The search query
 * @returns True if the query matches the text
 */
export function matchesSearch(text: string, query: string): boolean {
  if (!text || !query) return false;

  const normalizedText = normalizeForSearch(text);
  const normalizedQuery = normalizeForSearch(query);

  return normalizedText.includes(normalizedQuery);
}
