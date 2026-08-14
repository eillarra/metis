interface Translation {
  nl: string;
  en: string;
}

type UserRole = 'student' | 'place' | 'office';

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

interface FileTypeConfig {
  code: string;
  title: Translation;
  accept: string;
  visibility: UserRole[];
  uploadable: UserRole[];
  required: boolean;
  date_select: boolean;
  allow_public_access: boolean;
  extra_tags: string[];
}

interface PlacesConfig {
  form: CustomFormDefinition | null;
  set_disciplines_per_block: boolean;
  text_types: PlaceTextEntryType[];
  file_types: FileTypeConfig[];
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

interface GeneratedDocumentTypeConfig {
  code: string;
  title: Translation;
  template?: string | null;
}

interface PeriodConfig {
  certificate_items: TextEntryType[];
}

interface ProjectPlacesConfig {
  form?: CustomFormDefinition | null;
  set_disciplines_per_block?: boolean;
  text_types?: PlaceTextEntryType[];
  file_types: FileTypeConfig[];
}

interface ProjectConfig {
  timesheets?: TimesheetsConfig[];
  places?: ProjectPlacesConfig;
  generated_document_types?: GeneratedDocumentTypeConfig[];
}

interface EducationConfig {
  allow_different_blocks_per_user_in_project: boolean;
  automatic_internship_approval: boolean;
  project_text_types: ProjectTextEntryType[];
  place_contact_is_staff: boolean;
  send_welcome_email: boolean;
  has_certificate: boolean;
  generated_document_types?: GeneratedDocumentTypeConfig[];

  student_can_update_dates: boolean;
  student_sees_non_approved_internships: boolean;

  places: PlacesConfig;
  students: StudentsConfig;
  timesheets: TimesheetsConfig[];
}
