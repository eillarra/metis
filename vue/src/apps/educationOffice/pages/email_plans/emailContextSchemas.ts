/**
 * Frontend mirror of the backend EmailContextSchema registry.
 *
 * The backend (`metis/services/email_context.py`) is the source of truth and also
 * exposes `context_schema` on each EmailTemplate API response, so EmailTemplate
 * editors do not need this file — they read the schema from the API.
 *
 * EmailPlan editors, however, do not have a render endpoint that returns a
 * schema, so they derive it client-side from `recipient_filters.target_type`
 * using this mirror. Keep this in sync with `EMAIL_PLAN_SCHEMAS` on the backend.
 */

import type { EmailContextSchema } from '@/types/emails';

const INTERNSHIP_PLAN_KEYS = ['project', 'internship', 'period', 'place', 'student', 'user', 'base_url'];

const EMAIL_PLAN_SCHEMAS: Record<string, EmailContextSchema> = {
  students: {
    kind: 'plan.students',
    available_keys: ['project', 'student', 'user', 'base_url'],
    required_keys: ['user'],
  },
  students_with_internship: {
    kind: 'plan.students_with_internship',
    available_keys: INTERNSHIP_PLAN_KEYS,
    required_keys: ['internship', 'user'],
  },
  contacts: {
    kind: 'plan.contacts',
    available_keys: ['project', 'place', 'user', 'base_url'],
    required_keys: ['user'],
  },
  contacts_with_availability: {
    kind: 'plan.contacts_with_availability',
    available_keys: ['project', 'place', 'user', 'base_url'],
    required_keys: ['user'],
  },
  contacts_with_internship: {
    kind: 'plan.contacts_with_internship',
    available_keys: ['project', 'internship', 'place', 'student', 'user', 'base_url'],
    required_keys: ['internship', 'user'],
  },
  supervisors: {
    kind: 'plan.supervisors',
    available_keys: ['project', 'user', 'base_url'],
    required_keys: ['user'],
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

/**
 * Resolve the context schema for an EmailPlan target_type.
 * Falls back to the generic kitchen-sink schema when unknown.
 */
export function resolvePlanSchema(targetType: string | undefined): EmailContextSchema {
  if (!targetType) return GENERIC_SCHEMA;
  return EMAIL_PLAN_SCHEMAS[targetType] ?? GENERIC_SCHEMA;
}
