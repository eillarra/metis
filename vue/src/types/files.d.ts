interface FileTypeOption extends QuasarSelectOption {
  visibility: UserRole[];
  uploadable?: UserRole[];
  accept?: string;
  date_select?: boolean;
  allow_public_access?: boolean;
  extra_tags?: Tags;
}

interface RelatedFile extends ApiObject {
  url: Url;
  code: string;
  version: number;
  description: string;
  created_at: string;
  updated_at: string;
  tags: Tags;
  shared_url?: string | null; // Secure shared URL (null if not shareable)
  // -----
  _tags_dict?: TagsDict;
}

interface AutoFile {
  url: Url;
  description: string;
  tags: Tags;
  // -----
  type?: string;
}

interface ProjectDocumentType {
  id: number;
  project: number;
  period: number;
  track: number;
  code: string;
  name: string;
  accept: string;
  deadline: string | null;
  number_of_files: number;
}
