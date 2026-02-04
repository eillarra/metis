import { describe, it, expect } from 'vitest';
import { tags_to_dict } from '../tags';

describe('tags_to_dict', () => {
  it('handles empty array', () => {
    expect(tags_to_dict([])).toEqual({});
  });

  it('converts simple key:value tags', () => {
    const tags = ['key1:value1', 'key2:value2'];
    expect(tags_to_dict(tags)).toEqual({
      key1: 'value1',
      key2: 'value2',
    });
  });

  it('handles values with colons', () => {
    const tags = ['time:10:30', 'url:http://example.com'];
    expect(tags_to_dict(tags)).toEqual({
      time: '10:30',
      url: 'http://example.com',
    });
  });

  it('removes surrounding quotes from values', () => {
    const tags = ['key1:"value1"', 'key2:"complex value"'];
    expect(tags_to_dict(tags)).toEqual({
      key1: 'value1',
      key2: 'complex value',
    });
  });
});
