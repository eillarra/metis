interface FileTypeOption extends QuasarSelectOption {
  visibility: string[];
  accept?: string;
  date_select?: boolean;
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
  // -----
  _tags_dict?: TagsDict;
}

interface AutoFile {
  url: Url;
  description: string;
  tags: Tags;
  // -----
  type: string | undefined;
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
