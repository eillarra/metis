type EmailAddress = string;

interface EmailTemplate extends ApiObject {
  readonly self: ApiEndpoint;
  readonly rel_remarks: ApiEndpoint;
  readonly code: string;
  readonly description: string;
  readonly language: 'en' | 'nl';
  subject: string;
  body: string;
  add_office_in_bcc: boolean;
  readonly created_at: string;
  readonly updated_at: string;
  tags: Tags;
  // -----
  _tags_dict?: TagsDict;
}

interface Email extends ApiObject {
  sent_at: string;
  subject: string;
  to: EmailAddress[];
  bcc: EmailAddress[];
  reply_to: EmailAddress[];
  tags: Tags;
  // -----
  _tags_dict?: TagsDict;
}

interface FullEmail extends Email {
  body: string;
  internship: Internship;
}
