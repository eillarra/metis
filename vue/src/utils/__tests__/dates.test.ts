import { describe, it, expect, vi } from 'vitest';
import { formatDate, sumHours } from '../dates';
import { date as quasardate } from 'quasar';

// Mock Quasar
vi.mock('quasar', () => ({
  date: {
    formatDate: vi.fn((date, format) => `Formatted: ${date} ${format}`),
  },
}));

describe('formatDate', () => {
  it('calls quasar formatDate with default format', () => {
    formatDate('2023-01-01');
    expect(quasardate.formatDate).toHaveBeenCalledWith('2023-01-01', 'YYYY-MM-DD HH:mm');
  });

  it('calls quasar formatDate with custom format', () => {
    formatDate('2023-01-01', 'DD/MM/YYYY');
    expect(quasardate.formatDate).toHaveBeenCalledWith('2023-01-01', 'DD/MM/YYYY');
  });
});

describe('sumHours', () => {
  it('sums simple hours', () => {
    expect(sumHours(['01:00', '02:30'])).toBe('3:30');
  });

  it('handles minute overflow', () => {
    expect(sumHours(['00:45', '00:30'])).toBe('1:15');
  });

  it('sums multiple entries', () => {
    expect(sumHours(['01:00', '02:00', '03:00'])).toBe('6:00');
  });

  it('returns tuple when requested', () => {
    expect(sumHours(['01:30', '02:45'], true)).toEqual([4, 15]);
  });

  it('pads single digit minutes', () => {
    expect(sumHours(['1:05'])).toBe('1:05');
  });
});
