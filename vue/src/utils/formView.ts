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
  return labelText(option.label as AnyLabel, lang);
}

function valueLabel(options: (FieldOption | TranslatedFieldOption)[], value: unknown, lang: FormViewLanguage): string {
  const option =
    options.find((candidate) => candidate.value === value) ??
    options.find((candidate) => String(candidate.value) === String(value));
  if (!option) return value === null || value === undefined ? '' : String(value);
  return optionLabel(option, lang);
}

function otherText(field: ChoiceField, data: CustomFormData): string {
  if (!field.other_option) return '';

  const value = data[`${field.code}__${field.other_option}`];
  return typeof value === 'string' ? value.trim() : '';
}

function choiceText(field: ChoiceField, data: CustomFormData, lang: FormViewLanguage): string {
  const value = data[field.code];
  const other = otherText(field, data);

  if (field.multiple) {
    const values = Array.isArray(value) ? value : value === null || value === undefined || value === '' ? [] : [value];
    if (!values.length) return other ? `(${other})` : '';
    return values
      .map((item) => {
        const label = valueLabel(field.options, item, lang);
        return item === field.other_option && other ? `${label} (${other})` : label;
      })
      .join(', ');
  }

  if (value === null || value === undefined || value === '') return other ? `(${other})` : '';
  const label = valueLabel(field.options, value, lang);
  return value === field.other_option && other ? `${label} (${other})` : label;
}

function gridText(field: GridField, data: CustomFormData, lang: FormViewLanguage): string {
  const value = data[field.code];
  if (!value || typeof value !== 'object') return '';

  return field.rows
    .map((row) => {
      const option = (value as Record<string, unknown>)[String(row.value)];
      if (option === null || option === undefined || option === '') return '';
      return `${labelText(row.label as AnyLabel, lang)}: ${valueLabel(field.options, option, lang)}`;
    })
    .filter(Boolean)
    .join('\n');
}

function gridRows(field: GridField, data: CustomFormData, lang: FormViewLanguage): FormViewGridRow[] {
  const value = data[field.code];
  const selected = new Set((Array.isArray(value) ? value : []).map((item) => String(item)));

  return field.rows.map((row) => ({
    label: labelText(row.label as AnyLabel, lang),
    cells: field.options.map((option) => selected.has(`${row.value}_${option.value}`)),
  }));
}

function compositeRows(field: CompositeField, data: CustomFormData, lang: FormViewLanguage): string[][] {
  const value = data[field.code];
  if (!Array.isArray(value)) return [];

  return (value as unknown as Record<string, unknown>[]).map((row) =>
    field.fields.map((subfield) => {
      if (row === null || typeof row !== 'object' || Array.isArray(row)) return '';

      if (subfield.type === 'select' || subfield.type === 'option_group') {
        return choiceText(subfield as ChoiceField, row as CustomFormData, lang);
      }

      const cell = row[subfield.code];
      if (cell === null || cell === undefined || cell === '') return '';
      if (typeof cell === 'object') return JSON.stringify(cell);
      return String(cell);
    }),
  );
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
          const grid = field as GridField;
          const value = data[grid.code];

          if (Array.isArray(value)) {
            return {
              label,
              kind: 'grid',
              columns: grid.options.map((option) => optionLabel(option, lang)),
              rows: gridRows(grid, data, lang),
            };
          }

          return { label, kind: 'text', text: gridText(grid, data, lang) };
        }

        if (field.type === 'composite') {
          const composite = field as CompositeField;

          return {
            label,
            kind: 'table',
            columns: composite.fields.map((subfield) => labelText(subfield.label, lang)),
            tableRows: compositeRows(composite, data, lang),
          };
        }

        if (field.type === 'select' || field.type === 'option_group') {
          return { label, kind: 'text', text: choiceText(field as ChoiceField, data, lang) };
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
