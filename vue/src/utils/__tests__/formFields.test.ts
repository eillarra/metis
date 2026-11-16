import { describe, it, expect } from 'vitest';
import {
  isInputField,
  isDateTimeField,
  getInputType,
  getTextValue,
  fieldsetIsVisible,
  initializeFieldValue,
  validateField,
  validateForm,
  getPendingFields,
  createTimeValidator,
} from '../formFields';

describe('isInputField', () => {
  it.each(['text', 'textarea', 'number', 'email', 'tel', 'url'])('returns true for %s type', (type) => {
    expect(isInputField({ type })).toBe(true);
  });

  it.each(['date', 'time', 'datetime', 'select', 'option_group', 'composite'])('returns false for %s type', (type) => {
    expect(isInputField({ type })).toBe(false);
  });
});

describe('isDateTimeField', () => {
  it.each(['date', 'time', 'datetime'])('returns true for %s type', (type) => {
    expect(isDateTimeField({ type })).toBe(true);
  });

  it.each(['text', 'select', 'number'])('returns false for %s type', (type) => {
    expect(isDateTimeField({ type })).toBe(false);
  });
});

describe('getInputType', () => {
  it('converts datetime to datetime-local', () => {
    expect(getInputType('datetime')).toBe('datetime-local');
  });

  it('passes through other types unchanged', () => {
    expect(getInputType('text')).toBe('text');
    expect(getInputType('number')).toBe('number');
    expect(getInputType('email')).toBe('email');
  });
});

describe('getTextValue', () => {
  const translation = { en: 'English', nl: 'Dutch' };

  it('returns English when lang is en', () => {
    expect(getTextValue(translation, 'en')).toBe('English');
  });

  it('returns Dutch when lang is nl', () => {
    expect(getTextValue(translation, 'nl')).toBe('Dutch');
  });

  it('falls back to Dutch for unknown language', () => {
    expect(getTextValue(translation, 'fr')).toBe('Dutch');
  });
});

describe('fieldsetIsVisible', () => {
  it('returns true when no rule exists', () => {
    const fieldset = { fields: [] } as Fieldset;
    expect(fieldsetIsVisible(fieldset, {})).toBe(true);
  });

  describe('equals', () => {
    const rule = { type: 'equals' as const, field: 'show', value: 'yes' };

    it('returns true when rule matches', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { show: 'yes' })).toBe(true);
    });

    it('returns false when rule does not match', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { show: 'no' })).toBe(false);
    });

    it('returns false when rule field is missing from data', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, {})).toBe(false);
    });
  });

  describe('not_equals', () => {
    const rule = { type: 'not_equals' as const, field: 'show', value: 'yes' };

    it('returns true when values differ', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { show: 'no' })).toBe(true);
    });

    it('returns false when values are equal', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { show: 'yes' })).toBe(false);
    });

    it('returns true when field is absent (undefined !== "yes")', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, {})).toBe(true);
    });
  });

  describe('contains', () => {
    const rule = { type: 'contains' as const, field: 'tags', value: 'a' };

    it('returns true when array contains value', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { tags: ['a', 'b'] })).toBe(true);
    });

    it('returns false when array does not contain value', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { tags: ['b', 'c'] })).toBe(false);
    });

    it('returns true when string contains value', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { tags: 'alpha' })).toBe(true);
    });

    it('returns false when string does not contain value', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { tags: 'xyz' })).toBe(false);
    });
  });

  describe('not_contains', () => {
    const rule = { type: 'not_contains' as const, field: 'tags', value: 'a' };

    it('returns true when array does not contain value', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { tags: ['b', 'c'] })).toBe(true);
    });

    it('returns false when array contains value', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { tags: ['a', 'b'] })).toBe(false);
    });
  });

  describe('is_empty', () => {
    const rule = { type: 'is_empty' as const, field: 'flag' };

    it('returns true when field is absent', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, {})).toBe(true);
    });

    it('returns true when field is empty string', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { flag: '' })).toBe(true);
    });

    it('returns true when field is empty array', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { flag: [] })).toBe(true);
    });

    it('returns false when field has a value', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { flag: 'something' })).toBe(false);
    });

    it('returns true when field is an empty object', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { flag: {} } as unknown as CustomFormData)).toBe(true);
    });
  });

  describe('is_not_empty', () => {
    const rule = { type: 'is_not_empty' as const, field: 'flag' };

    it('returns true when field has a value', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { flag: 'something' })).toBe(true);
    });

    it('returns true when array is non-empty', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { flag: ['a'] })).toBe(true);
    });

    it('returns false when field is absent', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, {})).toBe(false);
    });

    it('returns false when field is empty string', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { flag: '' })).toBe(false);
    });

    it('returns false when field is empty array', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { flag: [] })).toBe(false);
    });

    it('returns false when field is an empty object', () => {
      expect(fieldsetIsVisible({ fields: [], rule }, { flag: {} } as unknown as CustomFormData)).toBe(false);
    });
  });

  it('reads a missing value and a missing rule value as the same', () => {
    const rule = { type: 'equals' as const, field: 'show' };
    expect(fieldsetIsVisible({ fields: [], rule }, {})).toBe(true);
    expect(fieldsetIsVisible({ fields: [], rule }, { show: null })).toBe(true);
  });

  it('reads a missing value and a null rule value as the same', () => {
    const rule = { type: 'equals' as const, field: 'show', value: null };
    expect(fieldsetIsVisible({ fields: [], rule }, {})).toBe(true);
  });
});

describe('initializeFieldValue', () => {
  it('returns empty string for text field', () => {
    const field = { type: 'text', code: 'name', label: { en: '', nl: '' } } as InputField;
    expect(initializeFieldValue(field)).toBe('');
  });

  it('returns empty array for multiple select', () => {
    const field = {
      type: 'select',
      code: 'tags',
      label: { en: '', nl: '' },
      multiple: true,
      options: [],
    } as ChoiceField;
    expect(initializeFieldValue(field)).toEqual([]);
  });

  it('returns empty array for multiple option_group', () => {
    const field = {
      type: 'option_group',
      code: 'opts',
      label: { en: '', nl: '' },
      multiple: true,
      options: [],
    } as ChoiceField;
    expect(initializeFieldValue(field)).toEqual([]);
  });

  it('returns empty array for composite field', () => {
    const field = { type: 'composite', code: 'items', label: { en: '', nl: '' }, fields: [] } as CompositeField;
    expect(initializeFieldValue(field)).toEqual([]);
  });

  it('returns empty object for single option_grid', () => {
    const field = { type: 'option_grid', code: 'grid', label: { en: '', nl: '' }, options: [], rows: [] } as GridField;
    expect(initializeFieldValue(field)).toEqual({});
  });
});

describe('validateField', () => {
  describe('non-required fields', () => {
    it('always returns true', () => {
      const field = { type: 'text', code: 'name', label: { en: '', nl: '' }, required: false } as InputField;
      expect(validateField(field, '')).toBe(true);
      expect(validateField(field, null)).toBe(true);
    });
  });

  describe('required text field', () => {
    const field = { type: 'text', code: 'name', label: { en: '', nl: '' }, required: true } as InputField;

    it('returns false for empty string', () => {
      expect(validateField(field, '')).toBe(false);
    });

    it('returns false for null', () => {
      expect(validateField(field, null)).toBe(false);
    });

    it('returns true for non-empty string', () => {
      expect(validateField(field, 'John')).toBe(true);
    });
  });

  describe('required multiple select', () => {
    const field = {
      type: 'select',
      code: 'tags',
      label: { en: '', nl: '' },
      required: true,
      multiple: true,
      options: [],
    } as ChoiceField;

    it('returns false for empty array', () => {
      expect(validateField(field, [])).toBe(false);
    });

    it('returns true for non-empty array', () => {
      expect(validateField(field, ['tag1'])).toBe(true);
    });
  });

  describe('required option_grid (single)', () => {
    const field = {
      type: 'option_grid',
      code: 'grid',
      label: { en: '', nl: '' },
      required: true,
      options: [],
      rows: [
        { value: 'q1', label: { en: 'Q1', nl: 'V1' } },
        { value: 'q2', label: { en: 'Q2', nl: 'V2' } },
      ],
    } as GridField;

    it('returns false when not all rows answered', () => {
      expect(validateField(field, { q1: 1 })).toBe(false);
    });

    it('returns true when all rows answered', () => {
      expect(validateField(field, { q1: 1, q2: 2 })).toBe(true);
    });
  });
});

describe('validateForm', () => {
  it('returns true for valid form', () => {
    const definition: CustomFormDefinition = {
      fieldsets: [
        {
          fields: [{ type: 'text', code: 'name', label: { en: 'Name', nl: 'Naam' }, required: true } as InputField],
        },
      ],
    };
    expect(validateForm(definition, { name: 'John' })).toBe(true);
  });

  it('returns false when required field is empty', () => {
    const definition: CustomFormDefinition = {
      fieldsets: [
        {
          fields: [{ type: 'text', code: 'name', label: { en: 'Name', nl: 'Naam' }, required: true } as InputField],
        },
      ],
    };
    expect(validateForm(definition, { name: '' })).toBe(false);
  });

  it('ignores hidden fieldsets', () => {
    const definition: CustomFormDefinition = {
      fieldsets: [
        {
          fields: [{ type: 'select', code: 'show', label: { en: '', nl: '' }, options: [] } as ChoiceField],
        },
        {
          rule: { type: 'equals', field: 'show', value: 'yes' },
          fields: [{ type: 'text', code: 'extra', label: { en: '', nl: '' }, required: true } as InputField],
        },
      ],
    };
    expect(validateForm(definition, { show: 'no', extra: '' })).toBe(true);
  });
});

describe('getPendingFields', () => {
  it('returns labels of required empty fields', () => {
    const definition: CustomFormDefinition = {
      fieldsets: [
        {
          fields: [
            { type: 'text', code: 'name', label: { en: 'Name', nl: 'Naam' }, required: true } as InputField,
            { type: 'email', code: 'email', label: { en: 'Email', nl: 'E-mail' }, required: true } as InputField,
          ],
        },
      ],
    };
    expect(getPendingFields(definition, { name: '', email: '' }, 'en')).toEqual(['Name', 'Email']);
  });

  it('excludes valid fields', () => {
    const definition: CustomFormDefinition = {
      fieldsets: [
        {
          fields: [
            { type: 'text', code: 'name', label: { en: 'Name', nl: 'Naam' }, required: true } as InputField,
            { type: 'email', code: 'email', label: { en: 'Email', nl: 'E-mail' }, required: true } as InputField,
          ],
        },
      ],
    };
    expect(getPendingFields(definition, { name: 'John', email: '' }, 'en')).toEqual(['Email']);
  });

  it('uses correct language for labels', () => {
    const definition: CustomFormDefinition = {
      fieldsets: [
        {
          fields: [{ type: 'text', code: 'name', label: { en: 'Name', nl: 'Naam' }, required: true } as InputField],
        },
      ],
    };
    expect(getPendingFields(definition, { name: '' }, 'nl')).toEqual(['Naam']);
  });
});

describe('createTimeValidator', () => {
  it('returns undefined when no compare value', () => {
    expect(createTimeValidator('gt', undefined)).toBeUndefined();
  });

  describe('gt (greater than)', () => {
    const validator = createTimeValidator('gt', '10:30')!;

    it('returns false for earlier time', () => {
      expect(validator(10, 0)).toBe(false);
    });

    it('returns false for equal time', () => {
      expect(validator(10, 30)).toBe(false);
    });

    it('returns true for later time', () => {
      expect(validator(10, 31)).toBe(true);
      expect(validator(11, 0)).toBe(true);
    });
  });

  describe('gte (greater than or equal)', () => {
    const validator = createTimeValidator('gte', '10:30')!;

    it('returns false for earlier time', () => {
      expect(validator(10, 0)).toBe(false);
    });

    it('returns true for equal time', () => {
      expect(validator(10, 30)).toBe(true);
    });

    it('returns true for later time', () => {
      expect(validator(11, 0)).toBe(true);
    });
  });

  describe('lt (less than)', () => {
    const validator = createTimeValidator('lt', '10:30')!;

    it('returns true for earlier time', () => {
      expect(validator(10, 0)).toBe(true);
    });

    it('returns false for equal time', () => {
      expect(validator(10, 30)).toBe(false);
    });

    it('returns false for later time', () => {
      expect(validator(11, 0)).toBe(false);
    });
  });

  describe('lte (less than or equal)', () => {
    const validator = createTimeValidator('lte', '10:30')!;

    it('returns true for earlier time', () => {
      expect(validator(10, 0)).toBe(true);
    });

    it('returns true for equal time', () => {
      expect(validator(10, 30)).toBe(true);
    });

    it('returns false for later time', () => {
      expect(validator(11, 0)).toBe(false);
    });
  });

  it('handles time without minutes', () => {
    const validator = createTimeValidator('gte', '14:00')!;
    expect(validator(14, 0)).toBe(true);
    expect(validator(13, 59)).toBe(false);
  });
});
