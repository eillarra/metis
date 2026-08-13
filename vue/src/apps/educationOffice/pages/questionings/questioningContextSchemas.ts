/**
 * Frontend mirror of the backend Questioning EmailContextSchema registry.
 *
 * Keep this in sync with `QUESTIONING_SCHEMAS` in
 * `metis/services/email_context.py`. Questioning emails do not have a backend
 * endpoint that returns a schema, so the editor derives it client-side from
 * `questioning.target_group`.
 */

import type { EmailContextSchema } from '@/types/emails';

const QUESTIONING_SCHEMAS: Record<string, EmailContextSchema> = {
  students: {
    kind: 'questioning.students',
    available_keys: ['project', 'student', 'user', 'questioning', 'base_url'],
    required_keys: ['questioning', 'student'],
  },
  students_with_internship: {
    kind: 'questioning.students_with_internship',
    available_keys: ['project', 'internship', 'student', 'user', 'questioning', 'base_url'],
    required_keys: ['questioning', 'student'],
  },
  project_places: {
    kind: 'questioning.project_places',
    available_keys: ['project', 'place', 'contact', 'user', 'questioning', 'confirm_uptodate_url', 'base_url'],
    required_keys: ['questioning', 'place'],
  },
  project_places_with_internship: {
    kind: 'questioning.project_places_with_internship',
    available_keys: [
      'project',
      'internship',
      'place',
      'contact',
      'user',
      'questioning',
      'confirm_uptodate_url',
      'base_url',
    ],
    required_keys: ['questioning', 'place'],
  },
};

const GENERIC_SCHEMA: EmailContextSchema = {
  kind: 'generic',
  available_keys: [
    'education',
    'project',
    'internship',
    'period',
    'place',
    'contact',
    'student',
    'user',
    'evaluation',
    'evaluation_period',
    'questioning',
    'project_place',
    'form_url',
    'base_url',
  ],
  required_keys: ['user'],
};

/** Resolve the context schema for a Questioning target_group. */
export function resolveQuestioningSchema(targetGroup: string | undefined): EmailContextSchema {
  if (!targetGroup) return GENERIC_SCHEMA;
  return QUESTIONING_SCHEMAS[targetGroup] ?? GENERIC_SCHEMA;
}
