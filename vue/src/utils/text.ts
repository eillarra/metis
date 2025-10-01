/**
 * Normalize text for search purposes by removing diacritics and converting to lowercase.
 * This allows "zoe" to match "Zoë", "cafe" to match "Café", etc.
 *
 * @param text - The text to normalize for search
 * @returns The normalized text suitable for case-insensitive, diacritic-insensitive matching
 */
function normalizeForSearch(text: string): string {
  if (!text) return '';

  return text
    .normalize('NFD') // Decompose characters with diacritics
    .replace(/[\u0300-\u036f]/g, '') // Remove diacritical marks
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
function matchesSearch(text: string, query: string): boolean {
  if (!text || !query) return false;

  const normalizedText = normalizeForSearch(text);
  const normalizedQuery = normalizeForSearch(query);

  return normalizedText.includes(normalizedQuery);
}

export { normalizeForSearch, matchesSearch };
