interface Translation {
  nl: string;
  en: string;
}

interface TextEntryType {
  code: string;
  title: Translation;
}

interface ProjectTextEntryType extends TextEntryType {
  signature_required: boolean;
}

interface PlaceTextEntryType extends TextEntryType {
  editable_by_place: boolean;
}

interface PlacesConfig {
  form: CustomFormDefinition | null;
  set_disciplines_per_block: boolean;
  text_types: PlaceTextEntryType[];
}

interface StudentsConfig {
  form: CustomFormDefinition | null;
}

interface TimesheetsConfig {
  code: string;
  title: Translation;
  template: string | null;
  visible: string[];
  form: CustomFormDefinition | null;
  discipline_id: number | null;
}

interface PeriodConfig {
  certificate_items: TextEntryType[];
}

interface EducationConfig {
  allow_different_blocks_per_user_in_project: boolean;
  automatic_internship_approval: boolean;
  project_text_types: ProjectTextEntryType[];
  place_contact_is_staff: boolean;
  send_welcome_email: boolean;
  student_update_dates: boolean;
  has_certificate: boolean;

  places: PlacesConfig;
  students: StudentsConfig;
  timesheets: TimesheetsConfig[];
}
