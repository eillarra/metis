interface Certificate extends ApiObject {
  self: ApiEndpoint;
  url: Url;
  is_approved: boolean;
  data: Record<string, string>;
  updated_by: UserTiny;
  updated_at: string;
}

interface InternshipBreak {
  start_date: string;
  end_date: string;
  id?: number; // Optional ID for existing breaks
}

interface InternshipConfig {
  intermediate_evaluations?: number | null;
}

interface Internship extends ApiObject {
  self: ApiEndpoint;
  rel_absences: ApiEndpoint;
  rel_certificates: ApiEndpoint;
  rel_evaluations: ApiEndpoint;
  rel_files: ApiEndpoint;
  rel_remarks: ApiEndpoint;
  rel_timesheets: ApiEndpoint;
  uuid: string;
  student: number | null;
  track: number | null;
  period: number | null;
  mentors: Mentor[];
  supervisors: Supervisor[];
  discipline: number | null;
  start_date: string;
  end_date: string;
  project_place: number | null;
  status: string;
  is_approved: boolean;
  updated_at: string;
  updated_by: UserTiny | null;
  tags: Tags;
  breaks: InternshipBreak[];
  config: InternshipConfig;
  // -----
  evaluation_periods?: [number, string, string, string][];
  // -----
  Student?: Student;
  Track?: Track | null;
  Period?: Period;
  Discipline?: Discipline;
  Project?: Project;
  ProjectPlace?: ProjectPlace;
  Place?: Place;
  EvaluationForm?: EvaluationForm;
  // -----
  _tags_dict?: TagsDict;
}

interface Mentor extends ApiObject {
  user: UserLastLogin;
}

interface Supervisor extends ApiObject {
  user: UserLastLogin;
}

interface Evaluation extends ApiObject {
  uuid: string;
  intermediate: number;
  name: string;
  url: string;
  form: number;
  data: EvaluationData;
  is_approved: boolean;
  is_self_evaluation: boolean;
  // -----
  form_definition?: EvaluationFormDefinition;
  Form?: EvaluationForm;
  evaluation_periods?: [number, string, string][];
}
