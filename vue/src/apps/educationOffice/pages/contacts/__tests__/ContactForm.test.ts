import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar, QCheckbox } from 'quasar';

import ContactForm from '../ContactForm.vue';
import { useStore } from '../../../store.js';

const apiPut = vi.hoisted(() => vi.fn());

vi.mock('@/axios', () => ({
  api: { put: apiPut },
}));

vi.mock('@/notify', () => ({
  notify: { success: vi.fn(), apiError: vi.fn() },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      place: 'Place | Places',
      mentor: 'Mentor | Mentors',
      admin: 'Admin | Admins',
      remark: 'Remark | Remarks',
      field: {
        email: 'Email',
        email_address: 'Email address | Email addresses',
      },
      form: {
        back: 'Back',
        send_welcome_email: 'Send welcome email',
        contact: {
          save: 'Save contact',
          delete: 'Delete contact',
          saved: 'Contact saved',
          send_welcome_email: 'Send welcome email',
          email: { add: 'Add an email address', added: 'Email added' },
        },
      },
    },
  },
});

const global = {
  plugins: [i18n, Quasar],
  stubs: {
    DialogForm: { template: '<div><slot name="tabs" /><slot name="page" /><slot name="footer" /></div>' },
    DialogFooter: { template: '<div><slot name="left" /><slot /></div>' },
    RemarksView: true,
    UpdatedByView: true,
    FormBtn: { props: ['label'], emits: ['click'], template: '<button @click="$emit(\'click\')">{{ label }}</button>' },
  },
};

function makeContact(overrides: Partial<Contact> = {}): Contact {
  return {
    id: 1,
    self: '/api/v1/educations/1/places/10/contacts/1/',
    place: 10,
    user: { id: 2, name: 'Jane Doe', email: 'jane@example.com' },
    is_admin: true,
    is_mentor: true,
    email_addresses: [],
    ...overrides,
  } as unknown as Contact;
}

describe('ContactForm', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    apiPut.mockResolvedValue({ data: { updated_at: '2026-01-01T00:00:00Z', updated_by: null } });
    useStore().educationPlaces = [{ id: 10, contacts: [{ id: 1 }] } as unknown as Place];
  });

  it('hides the mentor flag for a contact of an umbrella place', async () => {
    const wrapper = mount(ContactForm, { props: { obj: makeContact(), adminOnly: true }, global });
    await flushPromises();

    expect(wrapper.findAllComponents(QCheckbox)).toHaveLength(1);
    const admin = wrapper.findComponent(QCheckbox);
    expect(admin.props('modelValue')).toBe(true);
    expect(admin.props('disable')).toBe(true);
  });

  it('saves an umbrella contact without the mentor right', async () => {
    const wrapper = mount(ContactForm, {
      props: { obj: makeContact({ is_admin: false }), adminOnly: true },
      global,
    });
    await flushPromises();

    await wrapper
      .findAll('button')
      .find((button) => button.text() === 'Save contact')!
      .trigger('click');
    await flushPromises();

    expect(apiPut).toHaveBeenCalledWith(
      '/api/v1/educations/1/places/10/contacts/1/',
      expect.objectContaining({ is_mentor: false, is_admin: true, user_id: 2 }),
    );
  });

  it('keeps both flags for a contact of a regular place', async () => {
    const wrapper = mount(ContactForm, { props: { obj: makeContact() }, global });
    await flushPromises();

    expect(wrapper.findAllComponents(QCheckbox)).toHaveLength(2);
  });

  it('derives the admin-only mode from the place of the contact', async () => {
    const place = { id: 10, is_umbrella: true } as Place;
    const wrapper = mount(ContactForm, { props: { obj: makeContact({ Place: place }) }, global });
    await flushPromises();

    expect(wrapper.findAllComponents(QCheckbox)).toHaveLength(1);
  });
});
