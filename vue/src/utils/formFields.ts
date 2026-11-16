/**
 * Pure utility functions for custom form field handling.
 *
 * These functions are extracted from CustomFormFields.vue to enable unit testing
 * without the overhead of mounting Vue components with Quasar/i18n dependencies.
 */

type AnyField = InputField | ChoiceField | GridField | CompositeField;
type FormValue = string | number | string[] | number[] | null | BaseCustomFormData;

/**
 * Determines if a field is a basic input type (text, textarea, number, etc.).
 */
export function isInputField(field: { type: string }): boolean {
  return ['text', 'textarea', 'number', 'email', 'tel', 'url'].includes(field.type);
}

/**
 * Determines if a field is a date/time type.
 */
export function isDateTimeField(field: { type: string }): boolean {
  return ['date', 'time', 'datetime'].includes(field.type);
}

/**
 * Converts field type to HTML input type.
 */
export function getInputType(
  fieldType: string,
): 'text' | 'textarea' | 'number' | 'email' | 'tel' | 'url' | 'datetime-local' {
  if (fieldType === 'datetime') return 'datetime-local';
  return fieldType as 'text' | 'textarea' | 'number' | 'email' | 'tel' | 'url';
}

/**
 * Gets translated text value from a Translation object.
 */
export function getTextValue(translation: Translation, lang: string): string {
  return translation[lang as 'en' | 'nl'] || translation.nl;
}

/**
 * Determines if a value is empty, the same way the backend reads an empty rule value.
 */
function isEmptyValue(value: unknown): boolean {
  if (!value) return true;
  if (Array.isArray(value)) return value.length === 0;
  if (typeof value === 'object') return Object.keys(value).length === 0;
  return false;
}

/**
 * Determines if a fieldset should be visible based on its rule.
 */
export function fieldsetIsVisible(fieldset: Fieldset, formData: CustomFormData): boolean {
  if (!fieldset.rule) return true;
  const value = formData[fieldset.rule.field];
  switch (fieldset.rule.type) {
    case 'equals':
      // The backend reads a missing value and a null rule value as the same.
      return (value ?? null) === (fieldset.rule.value ?? null);
    case 'not_equals':
      return (value ?? null) !== (fieldset.rule.value ?? null);
    case 'contains':
      return Array.isArray(value)
        ? (value as (string | number)[]).includes(fieldset.rule.value as string | number)
        : typeof value === 'string' && value.includes(String(fieldset.rule.value));
    case 'not_contains':
      return Array.isArray(value)
        ? !(value as (string | number)[]).includes(fieldset.rule.value as string | number)
        : !(typeof value === 'string' && value.includes(String(fieldset.rule.value)));
    case 'is_empty':
      return isEmptyValue(value);
    case 'is_not_empty':
      return !isEmptyValue(value);
    default:
      return true;
  }
}

/**
 * Checks if a field supports multiple selection.
 */
function isMultiple(field: AnyField): boolean {
  return 'multiple' in field && Boolean(field.multiple);
}

/**
 * Initializes default values for form fields based on their types.
 */
export function initializeFieldValue(field: AnyField): FormValue {
  if (field.type === 'option_grid') {
    return isMultiple(field) ? [] : {};
  }
  if ((field.type === 'select' || field.type === 'option_group') && isMultiple(field)) {
    return [];
  }
  if (field.type === 'composite') {
    return [];
  }
  return '';
}

/**
 * Validates a single field based on its requirements and type.
 */
export function validateField(field: AnyField, value: FormValue): boolean {
  if (!field.required) return true;

  if ((field.type === 'select' || field.type === 'option_group' || field.type === 'option_grid') && isMultiple(field)) {
    return Array.isArray(value) && value.length > 0;
  }

  if (field.type === 'option_grid' && !isMultiple(field)) {
    const gridField = field as GridField;
    return (
      typeof value === 'object' && !Array.isArray(value) && Object.keys(value || {}).length === gridField.rows.length
    );
  }

  return value !== '' && value !== undefined && value !== null;
}

/**
 * Validates all fields in a form definition.
 */
export function validateForm(definition: CustomFormDefinition, formData: CustomFormData): boolean {
  return definition.fieldsets.every((fieldset) => {
    if (!fieldsetIsVisible(fieldset, formData)) return true;

    return fieldset.fields.every((field) => {
      const f = field as AnyField;
      return validateField(f, formData[f.code] as FormValue);
    });
  });
}

/**
 * Gets list of pending (required but empty) field labels.
 */
export function getPendingFields(definition: CustomFormDefinition, formData: CustomFormData, lang: string): string[] {
  const pending: string[] = [];

  definition.fieldsets.forEach((fieldset) => {
    if (!fieldsetIsVisible(fieldset, formData)) return;

    fieldset.fields.forEach((field) => {
      const f = field as AnyField;
      if (f.required && !validateField(f, formData[f.code] as FormValue)) {
        pending.push(getTextValue(f.label, lang));
      }
    });
  });

  return pending;
}

/**
 * Compares two time values for validation.
 * Returns a validation function for time inputs.
 */
export function createTimeValidator(
  validationType: 'gt' | 'gte' | 'lt' | 'lte',
  compareValue: string | undefined,
): ((hr: number, min: number | null) => boolean) | undefined {
  if (!compareValue) return undefined;

  const compareTimeParts = compareValue.split(':');
  const compareHours = parseInt(compareTimeParts[0], 10);
  const compareMinutes = parseInt(compareTimeParts[1] || '0', 10);
  const compareTime = compareHours * 60 + compareMinutes;

  return (hr: number, min: number | null) => {
    const currentTime = hr * 60 + (min || 0);

    switch (validationType) {
      case 'gt':
        return currentTime > compareTime;
      case 'gte':
        return currentTime >= compareTime;
      case 'lt':
        return currentTime < compareTime;
      case 'lte':
        return currentTime <= compareTime;
      default:
        return true;
    }
  };
}
