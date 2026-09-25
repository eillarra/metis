import { describe, it, expect } from 'vitest';
import { normalizeForSearch, matchesSearch } from '../text';

describe('normalizeForSearch', () => {
  it('returns empty string for null/undefined/empty input', () => {
    expect(normalizeForSearch('')).toBe('');
    // @ts-expect-error -- intentionally invalid arguments
    expect(normalizeForSearch(null)).toBe('');
    // @ts-expect-error -- intentionally invalid arguments
    expect(normalizeForSearch(undefined)).toBe('');
  });

  it('converts to lowercase', () => {
    expect(normalizeForSearch('Hello World')).toBe('hello world');
  });

  it('removes diacritics', () => {
    expect(normalizeForSearch('Crème Brûlée')).toBe('creme brulee');
    expect(normalizeForSearch('Zoë')).toBe('zoe');
  });

  it('trims whitespace', () => {
    expect(normalizeForSearch('  spaces  ')).toBe('spaces');
  });

  it('handles mixed cases', () => {
    expect(normalizeForSearch('  Héllo   ')).toBe('hello');
  });
});

describe('matchesSearch', () => {
  it('returns false for empty query or text', () => {
    expect(matchesSearch('text', '')).toBe(false);
    expect(matchesSearch('', 'query')).toBe(false);
  });

  it('matches exact strings', () => {
    expect(matchesSearch('hello', 'hello')).toBe(true);
  });

  it('matches case insensitively', () => {
    expect(matchesSearch('Hello', 'hello')).toBe(true);
    expect(matchesSearch('hello', 'HELLO')).toBe(true);
  });

  it('matches ignoring diacritics', () => {
    expect(matchesSearch('Crème', 'creme')).toBe(true);
    expect(matchesSearch('creme', 'Crème')).toBe(true);
  });

  it('matches partial strings', () => {
    expect(matchesSearch('Hello World', 'World')).toBe(true);
    expect(matchesSearch('Hello World', 'lo Wo')).toBe(true);
  });
});
