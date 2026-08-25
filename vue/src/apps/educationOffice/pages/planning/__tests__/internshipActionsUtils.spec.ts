import { describe, expect, it } from 'vitest';

import {
  getPlaceAdminRecipientsLabel,
  getPlaceAdmins,
  getPlaceEmailCode,
  hasPlaceAdmin,
  isPlaceEmailCode,
} from '../internshipActionsUtils';

function makeContact(over: Partial<Contact> = {}): Contact {
  const base: Contact = {
    self: 'contact/' as ApiEndpoint,
    rel_remarks: 'contact/remarks/' as ApiEndpoint,
    user: {
      self: 'user/' as ApiEndpoint,
      id: 1,
      name: 'Admin User',
      username: 'admin',
      email: 'admin@example.com',
      first_name: 'Admin',
      last_name: 'User',
      is_active: true,
      last_login: null,
    },
    is_admin: true,
    is_staff: false,
    is_mentor: false,
    remark_count: 0,
    place: 1,
    email_addresses: [],
    updated_at: '2026-01-01T00:00:00Z',
    updated_by: null,
  } as unknown as Contact;
  return { ...base, ...over, user: { ...base.user, ...over.user } } as unknown as Contact;
}

function makePlace(contacts: Contact[]): Place {
  return {
    self: 'place/' as ApiEndpoint,
    rel_addresses: 'place/addresses/' as ApiEndpoint,
    rel_contacts: 'place/contacts/' as ApiEndpoint,
    rel_files: 'place/files/' as ApiEndpoint,
    rel_phone_numbers: 'place/phone_numbers/' as ApiEndpoint,
    rel_remarks: 'place/remarks/' as ApiEndpoint,
    rel_texts: 'place/texts/' as ApiEndpoint,
    parent: null,
    education: 1,
    location: 1,
    type: 1,
    name: 'Place',
    code: 'P1',
    default_language: 'nl',
    addresses: [],
    contacts,
    phone_numbers: [],
    updated_at: '2026-01-01T00:00:00Z',
    updated_by: null,
    remark_count: 0,
    is_flagged: false,
    tags: {} as Tags,
    info_sheet: {} as CustomFormData,
  } as unknown as Place;
}

describe('getPlaceEmailCode', () => {
  it('returns internship.definitive when automatic_internship_approval is true', () => {
    expect(getPlaceEmailCode({ automatic_internship_approval: true } as EducationConfig)).toBe('internship.definitive');
  });

  it('returns internship.approve when automatic_internship_approval is false', () => {
    expect(getPlaceEmailCode({ automatic_internship_approval: false } as EducationConfig)).toBe('internship.approve');
  });

  it('returns internship.approve when configuration is undefined', () => {
    expect(getPlaceEmailCode(undefined)).toBe('internship.approve');
  });
});

describe('hasPlaceAdmin', () => {
  it('returns false when the place is undefined', () => {
    expect(hasPlaceAdmin(undefined)).toBe(false);
  });

  it('returns false when the place has no contacts', () => {
    expect(hasPlaceAdmin(makePlace([]))).toBe(false);
  });

  it('returns false when the place has only non-admin contacts (mentors/staff)', () => {
    const mentor = makeContact({ is_admin: false, is_mentor: true });
    expect(hasPlaceAdmin(makePlace([mentor]))).toBe(false);
  });

  it('returns true when the place has at least one admin contact', () => {
    const admin = makeContact({ is_admin: true });
    expect(hasPlaceAdmin(makePlace([admin]))).toBe(true);
  });

  it('returns true when the place has an admin among several contacts', () => {
    const mentor = makeContact({ is_admin: false, is_mentor: true });
    const admin = makeContact({ is_admin: true, user: { ...mentor.user, email: 'a@x.test' } as UserLastLogin });
    expect(hasPlaceAdmin(makePlace([mentor, admin]))).toBe(true);
  });
});

describe('getPlaceAdmins', () => {
  it('returns only the admin contacts', () => {
    const mentor = makeContact({ is_admin: false, is_mentor: true });
    const admin = makeContact({ is_admin: true });
    const admins = getPlaceAdmins(makePlace([mentor, admin]));
    expect(admins).toEqual([admin]);
  });

  it('returns an empty array when the place is undefined', () => {
    expect(getPlaceAdmins(undefined)).toEqual([]);
  });
});

describe('getPlaceAdminRecipientsLabel', () => {
  it('returns an empty string when no admin exists', () => {
    expect(getPlaceAdminRecipientsLabel(makePlace([]))).toBe('');
  });

  it('returns "name <email>" for a single admin', () => {
    const admin = makeContact();
    expect(getPlaceAdminRecipientsLabel(makePlace([admin]))).toBe('Admin User <admin@example.com>');
  });

  it('joins multiple admins with a comma', () => {
    const a = makeContact();
    const b = makeContact({ user: { ...a.user, name: 'Other', email: 'other@example.com' } as UserLastLogin });
    const label = getPlaceAdminRecipientsLabel(makePlace([a, b]));
    expect(label).toBe('Admin User <admin@example.com>, Other <other@example.com>');
  });
});

describe('isPlaceEmailCode', () => {
  it('returns true for the place-directed codes', () => {
    expect(isPlaceEmailCode('internship.approve')).toBe(true);
    expect(isPlaceEmailCode('internship.definitive')).toBe(true);
  });

  it('returns false for student-directed or unknown codes', () => {
    expect(isPlaceEmailCode('internship.approved')).toBe(false);
    expect(isPlaceEmailCode('internship.definitive.student')).toBe(false);
    expect(isPlaceEmailCode('unknown')).toBe(false);
  });
});
