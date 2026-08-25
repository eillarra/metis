/**
 * Pure helpers for internship actions, extracted for testability.
 *
 * Kept free of Vue imports so they can be unit-tested in isolation.
 */

/**
 * Email codes directed at the place (admin) rather than the student.
 *
 * The resend button only ever sends one of these, mirroring the branching used
 * when an internship is marked definitive.
 */
const PLACE_EMAIL_CODES = new Set(['internship.approve', 'internship.definitive']);

/**
 * Return the place-directed email code for an internship's education configuration.
 *
 * When automatic approval is enabled, marking definitive sends the
 * `internship.definitive` template; otherwise it sends `internship.approve`.
 *
 * @param configuration - The education configuration. May be undefined when the
 *   education is not loaded yet; in that case the manual-approval code is returned.
 * @returns The place-directed email code.
 */
export function getPlaceEmailCode(configuration?: EducationConfig): string {
  return configuration?.automatic_internship_approval ? 'internship.definitive' : 'internship.approve';
}

/**
 * Return the admin contacts of a place.
 *
 * @param place - The internship's place, or undefined when the internship has none yet.
 * @returns The contacts flagged as admin. Empty when the place is missing or has no admin.
 */
export function getPlaceAdmins(place?: Place): Contact[] {
  return (place?.contacts ?? []).filter((c) => c.is_admin);
}

/**
 * Return whether a place has at least one admin contact.
 *
 * Used to disable the "make definitive" action when no recipient would receive
 * the acceptance email.
 *
 * @param place - The internship's place, or undefined.
 * @returns True when at least one admin contact exists.
 */
export function hasPlaceAdmin(place?: Place): boolean {
  return getPlaceAdmins(place).length > 0;
}

/**
 * Return a readable recipient summary for the admin contacts of a place.
 *
 * @param place - The internship's place, or undefined.
 * @returns A comma-separated list of "name <email>" for each admin, or a fallback
 *   when none exist.
 */
export function getPlaceAdminRecipientsLabel(place?: Place): string {
  const admins = getPlaceAdmins(place);

  if (admins.length === 0) {
    return '';
  }

  return admins
    .map((c) => {
      const name = c.user?.name ?? c.user?.email ?? '';
      return name && c.user?.email && name !== c.user.email ? `${name} <${c.user.email}>` : (c.user?.email ?? name);
    })
    .filter(Boolean)
    .join(', ');
}

/**
 * Return whether an email code is directed at the place (admin).
 *
 * @param code - The email template code.
 * @returns True when the code is place-directed.
 */
export function isPlaceEmailCode(code: string): boolean {
  return PLACE_EMAIL_CODES.has(code);
}
