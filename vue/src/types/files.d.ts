interface FileTypeOption extends QuasarSelectOption {
  visibility: string[];
  date_select?: boolean;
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
