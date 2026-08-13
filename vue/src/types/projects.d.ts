interface ProjectTiny extends ApiObject {
  name: string;
  full_name: string;
}

interface Project extends ProjectTiny {
  self: ApiEndpoint;
  rel_emails: ApiEndpoint;
  rel_email_plans: ApiEndpoint;
  rel_files: ApiEndpoint;
  rel_internships: ApiEndpoint;
  rel_places: ApiEndpoint;
  rel_questionings: ApiEndpoint;
  rel_students: ApiEndpoint;
  rel_supervisors: ApiEndpoint;
  rel_texts: ApiEndpoint;
  education: number;
  uuid: string;
  periods: Period[];
  configuration: {
    timesheets: TimesheetsConfig[];
    places: PlacesConfig;
    file_types: FileTypeConfig[];
  };
  document_types: ProjectDocumentType[];
  updated_at: string;
  updated_by: UserTiny;
  // -----
  Education?: Education;
}

interface Period extends ApiObject {
  program_internship: number;
  name: string;
  full_name: string;
  start_date: string;
  end_date: string;
  updated_at: string;
  updated_by: UserTiny;
  configuration: PeriodConfig;
  // -----
  ProgramInternship?: ProgramInternship;
}

interface ProjectSupervisor extends ApiObject {
  rel_remarks: ApiEndpoint;
  user: UserLastLogin;
  updated_at: string;
  updated_by: UserTiny | null;
}
