/**
 * Frontend mirror of the backend template validation (`validate_template`).
 *
 * Used by editors that do not get `warnings` from a backend render endpoint
 * (e.g. EmailPlan, whose `render_preview/` does not return warnings). EmailTemplate
 * editors read warnings directly from the `render/` response instead.
 *
 * Keep this in sync with `metis/services/email_context.py::validate_template`.
 */

import type { EmailContextSchema } from '@/types/emails';

const TAG_RE = /{{\s*([a-zA-Z_][a-zA-Z0-9_]*)([\w.]*)\s*}}/g;

/** Top-level context keys referenced by `{{ key.… }}` tags. */
export function parseTemplateTags(body: string): string[] {
  const keys = new Set<string>();
  let m: RegExpExecArray | null;
  while ((m = TAG_RE.exec(body)) !== null) {
    keys.add(m[1]);
  }
  return [...keys].sort();
}

/** `CODE` values from `{{ obj.<prefix>_CODE }}` tags for a specific object. */
export function parseTypedFileTypeCodes(body: string, obj: string, prefix: string): string[] {
  const re = new RegExp(`{{\\s*${obj}\\.${prefix}([a-zA-Z0-9_]+)\\s*}}`, 'g');
  const codes = new Set<string>();
  let m: RegExpExecArray | null;
  while ((m = re.exec(body)) !== null) {
    codes.add(m[1]);
  }
  return [...codes].sort();
}

export interface TemplateValidationContext {
  project_file_type_codes?: string[];
  places_file_type_codes?: string[];
  document_type_codes?: string[];
}

/** Warn-only validation. Returns human-readable warnings (empty = valid). */
export function validateTemplateBody(
  body: string,
  schema: EmailContextSchema,
  ctx: TemplateValidationContext = {},
): string[] {
  const warnings: string[] = [];
  const available = new Set(schema.available_keys);

  for (const key of parseTemplateTags(body)) {
    if (!available.has(key)) {
      warnings.push(`'{{ ${key}… }}' is not available for this template kind (${schema.kind}).`);
    }
  }

  if (available.has('project')) {
    for (const code of parseTypedFileTypeCodes(body, 'project', 'get_shared_url_')) {
      if (ctx.project_file_type_codes && !ctx.project_file_type_codes.includes(code)) {
        warnings.push(`File type '${code}' is not available for the selected project.`);
      }
    }
  }
  if (available.has('internship')) {
    for (const code of parseTypedFileTypeCodes(body, 'internship', 'get_shared_url_')) {
      if (ctx.places_file_type_codes && !ctx.places_file_type_codes.includes(code)) {
        warnings.push(`File type '${code}' is not available for the selected project.`);
      }
    }
    for (const code of parseTypedFileTypeCodes(body, 'internship', 'get_shared_document_url_')) {
      if (ctx.document_type_codes && !ctx.document_type_codes.includes(code)) {
        warnings.push(`Document type '${code}' is not available for the selected project.`);
      }
    }
  }

  return warnings;
}
