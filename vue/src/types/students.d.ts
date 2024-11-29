interface Student extends ApiObject {
  self: ApiEndpoint;
  rel_form_responses: ApiEndpoint;
  rel_remarks: ApiEndpoint;
  project: number;
  user: number;
  block: number;
  track: number | null;
  number: string | null;
  is_active: boolean;
  remark_count: number;
  tags: Tags;
  info_sheet: CustomFormData;
  // -----
  Project?: Project | ProjectTiny;
  User?: StudentUser;
  Block?: Block;
  Track?: Track;
  // -----
  _tags_dict?: TagsDict;
}

interface StudentUser extends User {
  rel_addresses: ApiEndpoint;
  student_set: Student[];
}
