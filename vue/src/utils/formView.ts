/**
 * Builds a read-only view of a filled-in custom form.
 *
 * Kept out of the component so the presentation of every field type (choice labels,
 * the free text of an "other" option, grids, composite rows, hidden fieldsets) can be
 * tested on its own.
 */

import { fieldsetIsVisible, getTextValue } from './formFields';

export type FormViewLanguage = 'nl' | 'en';

type AnyLabel = Translation | string | undefined;
type FormValues = Record<string, unknown>;

export interface FormViewGridRow {
  label: string;
  cells: boolean[];
}

export interface FormViewTextField {
  label: string;
  kind: 'text';
  text: string;
}

export interface FormViewGridField {
  label: string;
  kind: 'grid';
  columns: string[];
  rows: FormViewGridRow[];
}

export interface FormViewTableField {
  label: string;
  kind: 'table';
  columns: string[];
  tableRows: string[][];
}

export type FormViewField = FormViewTextField | FormViewGridField | FormViewTableField;

export interface FormViewSection {
  legend: string | null;
  description: string | null;
  fields: FormViewField[];
}

function labelText(label: AnyLabel, lang: FormViewLanguage): string {
  if (!label) return '';
  if (typeof label === 'string') return label;
  return getTextValue(label, lang) || label.nl || label.en || '';
}

function optionLabel(option: FieldOption | TranslatedFieldOption, lang: FormViewLanguage): string {
  return labelText(option.label, lang);
}

function valueLabel(options: (FieldOption | TranslatedFieldOption)[], value: unknown, lang: FormViewLanguage): string {
  if (value === null || value === undefined || value === '') return '';

  const option =
    options.find((candidate) => candidate.value === value) ??
    options.find((candidate) => String(candidate.value) === String(value));

  // A value that is no longer an option has no label; keep the stored value so the
  // answer does not look empty to whoever reads an older sheet.
  if (option) return optionLabel(option, lang);
  return typeof value === 'object' ? JSON.stringify(value) : String(value);
}

function otherText(field: ChoiceField, data: FormValues): string {
  if (!field.other_option) return '';

  const value = data[`${field.code}__${field.other_option}`];
  return typeof value === 'string' ? value.trim() : '';
}

function choiceItemText(field: ChoiceField, item: unknown, other: string, lang: FormViewLanguage): string {
  const label = valueLabel(field.options, item, lang);
  if (String(item) !== String(field.other_option) || !other) return label;
  return `${label} (${other})`;
}

function choiceText(field: ChoiceField, data: FormValues, lang: FormViewLanguage): string {
  const value = data[field.code];
  const other = otherText(field, data);

  if (field.multiple) {
    const values = Array.isArray(value) ? value : value === null || value === undefined || value === '' ? [] : [value];
    return values
      .map((item) => choiceItemText(field, item, other, lang))
      .filter(Boolean)
      .join(', ');
  }

  if (value === null || value === undefined || value === '') return '';
  return choiceItemText(field, value, other, lang);
}

function gridIsMultiple(field: GridField, value: unknown): boolean {
  if (typeof field.multiple === 'boolean') return field.multiple;
  // Definitions stored before the field carried `multiple` can still be classified by
  // the shape of their value. Without a value, the backend default applies.
  return Array.isArray(value) || value === null || value === undefined;
}

function gridText(field: GridField, data: FormValues, lang: FormViewLanguage): string {
  const value = data[field.code];
  if (!value || typeof value !== 'object' || Array.isArray(value)) return '';

  return field.rows
    .map((row) => {
      const option = (value as FormValues)[String(row.value)];
      const label = valueLabel(field.options, option, lang);
      return label ? `${labelText(row.label, lang)}: ${label}` : '';
    })
    .filter(Boolean)
    .join('\n');
}

function gridRows(field: GridField, data: FormValues, lang: FormViewLanguage): FormViewGridRow[] {
  const value = data[field.code];
  const selected = new Set((Array.isArray(value) ? value : []).map((item) => String(item)));

  return field.rows.map((row) => ({
    label: labelText(row.label, lang),
    cells: field.options.map((option) => selected.has(`${row.value}_${option.value}`)),
  }));
}

function compositeRows(field: CompositeField, data: FormValues, lang: FormViewLanguage): string[][] {
  const value = data[field.code];
  if (!Array.isArray(value)) return [];

  return value.map((row) => {
    if (row === null || typeof row !== 'object' || Array.isArray(row)) {
      return field.fields.map(() => '');
    }

    const rowData = row as FormValues;
    return field.fields.map((subfield) => {
      if (subfield.type === 'select' || subfield.type === 'option_group') {
        return choiceText(subfield, rowData, lang);
      }

      const cell = rowData[subfield.code];
      if (cell === null || cell === undefined || cell === '') return '';
      if (typeof cell === 'object') return JSON.stringify(cell);
      return String(cell);
    });
  });
}

/**
 * Turn form data into sections of labelled values to display.
 *
 * Fieldsets hidden by their rule are left out, just as they are in the form itself.
 *
 * @param definition - The definition of the form.
 * @param data - The data that was filled in.
 * @param lang - The language to show the labels in.
 * @returns The sections to render, in the order of the definition.
 */
export function buildFormView(
  definition: CustomFormDefinition,
  data: CustomFormData,
  lang: FormViewLanguage,
): FormViewSection[] {
  return definition.fieldsets
    .filter((fieldset) => fieldsetIsVisible(fieldset, data))
    .map((fieldset) => ({
      legend: fieldset.legend ? labelText(fieldset.legend, lang) : null,
      description: fieldset.description ? labelText(fieldset.description, lang) : null,
      fields: fieldset.fields.map((field): FormViewField => {
        const label = labelText(field.label, lang);

        if (field.type === 'option_grid') {
          if (gridIsMultiple(field, data[field.code])) {
            return {
              label,
              kind: 'grid',
              columns: field.options.map((option) => optionLabel(option, lang)),
              rows: gridRows(field, data, lang),
            };
          }

          return { label, kind: 'text', text: gridText(field, data, lang) };
        }

        if (field.type === 'composite') {
          return {
            label,
            kind: 'table',
            columns: field.fields.map((subfield) => labelText(subfield.label, lang)),
            tableRows: compositeRows(field, data, lang),
          };
        }

        if (field.type === 'select' || field.type === 'option_group') {
          return { label, kind: 'text', text: choiceText(field, data, lang) };
        }

        const value = data[field.code];
        let text = '';
        if (value !== null && value !== undefined) {
          text = typeof value === 'object' ? JSON.stringify(value) : String(value);
        }

        return { label, kind: 'text', text };
      }),
    }));
}
