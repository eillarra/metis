type EmailAddress = string;

interface EmailContextSchema {
  kind: string;
  available_keys: string[];
  required_keys: string[];
}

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
  context_schema: EmailContextSchema;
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

interface EmailPlan extends ApiObject {
  readonly self: ApiEndpoint;
  readonly rel_remarks: ApiEndpoint;
  subject: string;
  content: string;
  recipient_filters: {
    target_type:
      | 'students'
      | 'students_with_internship'
      | 'contacts'
      | 'contacts_with_availability'
      | 'contacts_with_internship'
      | 'supervisors';
    period_ids?: number[];
    discipline_ids?: number[];
    missing_self_evaluation?: boolean;
    pending_hour_approval?: boolean;
    internship_tags?: string[];
    is_active?: boolean;
    custom_recipient_ids?: number[];
  };
  send_at: string;
  is_draft: boolean;
  is_direct: boolean;
  processed_at?: string;
  created_by: UserTiny;
  readonly created_at: string;
  recipient_count: number;
  // -----
  recipients?: UserTiny[];
}

interface EmailPlanTiny extends ApiObject {
  readonly self: ApiEndpoint;
  subject: string;
  send_at: string;
  is_draft: boolean;
  is_direct: boolean;
  processed_at?: string;
  created_by: UserTiny;
  readonly created_at: string;
}
