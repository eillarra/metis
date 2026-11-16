interface Translation {
  nl: string;
  en: string;
}

interface TranslatedFieldOption {
  value: string | number;
  label: string;
}

interface FieldOption {
  value: string | number | null;
  label: Translation;
}

interface FormField {
  type: string;
  code: string;
  label: Translation;
  required?: boolean;
  collapsed?: boolean;
  validation?: {
    type: 'lt' | 'lte' | 'gt' | 'gte';
    field: string;
  };
}

interface InputField extends FormField {
  type: 'text' | 'textarea' | 'number' | 'date' | 'time' | 'datetime' | 'email' | 'tel' | 'url';
  mask?: string;
  placeholder?: Translation;
}

interface ChoiceField extends FormField {
  type: 'select' | 'option_group';
  options: (FieldOption | TranslatedFieldOption)[];
  multiple?: boolean;
  other_option?: string;
  other_label?: Translation;
}

interface CompositeField extends FormField {
  type: 'composite';
  fields: (InputField | ChoiceField)[];
}

interface GridField extends FormField {
  type: 'option_grid';
  options: (FieldOption | TranslatedFieldOption)[];
  rows: (FieldOption | TranslatedFieldOption)[];
  multiple?: boolean;
}

interface FieldsetRule {
  type: 'equals' | 'not_equals' | 'contains' | 'not_contains' | 'is_empty' | 'is_not_empty';
  field: string;
  value?: string | number | boolean | null;
}

interface Fieldset {
  fields: (InputField | ChoiceField | GridField | CompositeField)[];
  legend?: Translation;
  description?: Translation;
  rule?: FieldsetRule;
}

interface CustomFormDefinition {
  title?: Translation;
  task_cta?: Translation;
  description?: Translation;
  fieldsets: Fieldset[];
}

type BaseCustomFormData = Record<string, string | number | string[] | number[] | null>;
type CustomFormData = Record<string, string | number | string[] | number[] | null | BaseCustomFormData>;

interface CustomFormResponse extends ApiObjectUpdated {
  self: ApiEndpoint;
  questioning: number;
  object_id: number;
  data: CustomFormData;
  // -----
  _object?: Student | ProjectPlace;
}

interface TopsConstraint {
  code: string;
  limit: number;
}

interface TopsLocationsConstraint extends TopsConstraint {
  code: 'locations';
  location_codes: PlaceLocation['code'][];
}

interface TopsPostcodesConstraint extends TopsConstraint {
  code: 'postcodes';
  postcodes: Address['postcode'][];
}

interface TopsFormDefinition {
  title?: Translation;
  task_cta?: Translation;
  description?: Translation;
  type: 'project_places' | 'regions';
  num_tops: number;
  constraints: TopsConstraint[];
  require_motivation: boolean;
  triage_question?: Translation;
  triage_yes?: Translation;
}

interface TopsForm extends ApiObjectUpdated {
  code: 'student_tops';
  definition: TopsFormDefinition;
}

interface TopsFormData {
  tops: number[] | null;
  motivation?: Record<number, string>;
}

interface TopsFormResponse extends CustomFormResponse {
  data: TopsFormData;
}
