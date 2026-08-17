import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';
import { nextTick } from 'vue';

import EmailDialog from '../EmailDialog.vue';

// Mock i18n with the keys used by the component
const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      form: {
        email: {
          resend: 'Resend',
          resent: 'Email resent',
          confirm_resend: 'Are you sure you want to resend this email ({subject})?',
          resend_queued: 'A resend of this email is already queued',
        },
      },
      copied_to_clipboard: 'Copied',
    },
  },
} as any);

// Mock the api module
const postMock = vi.fn();
const getMock = vi.fn().mockResolvedValue({ data: {} });
vi.mock('@/axios', () => ({
  api: {
    get: (...args: unknown[]) => getMock(...args),
    post: (...args: unknown[]) => postMock(...args),
  },
}));

// Mock the notify module
const notifySuccess = vi.fn();
const notifyWarning = vi.fn();
const notifyInfo = vi.fn();
vi.mock('@/notify', () => ({
  notify: {
    success: (...args: unknown[]) => notifySuccess(...args),
    warning: (...args: unknown[]) => notifyWarning(...args),
    info: (...args: unknown[]) => notifyInfo(...args),
  },
}));

// Mock the confirm helper: invoke the callback synchronously
const confirmMock = vi.fn((message: string, okCallback: () => void) => okCallback());
vi.mock('@/dialog', () => ({
  confirm: (message: string, okCallback: () => void) => confirmMock(message, okCallback),
}));

// Mock formatDate
vi.mock('@/utils/dates', () => ({
  formatDate: (value: unknown) => String(value ?? ''),
}));

// Mock icons to avoid pulling the full icon set
vi.mock('@/icons', () => ({
  iconCopy: 'copy',
  iconEmail: 'email',
  iconSend: 'send',
}));

// Stub heavy child components
const FullDialogStub = {
  template: '<div class="full-dialog-stub"><slot name="tabs" /><slot name="page" /><slot name="footer" /></div>',
};

const DialogFooterStub = {
  // Render the `left` slot so the Resend button shows up; the default slot
  // is intentionally empty (no primary action on a read-only email dialog).
  template: '<div class="dialog-footer-stub"><slot name="left" /><slot /></div>',
};

const FormBtnStub = {
  // No explicit @click emit: the parent's @click falls through to this
  // single-root button as a native listener (Vue attribute fallthrough),
  // which is how the real FormBtn is consumed.
  template: '<button class="form-btn-stub">{{ label }}</button>',
  props: ['label', 'icon', 'color', 'unelevated', 'outline'],
};

const MarkdownToastViewerStub = {
  template: '<div class="markdown-stub" />',
};

const baseEmail = (overrides: Partial<Email> = {}): Email =>
  ({
    id: 1,
    self: '/api/v1/educations/1/projects/1/emails/1/',
    from_email: 'office@ugent.be',
    to: ['student@ugent.be'],
    bcc: [],
    reply_to: [],
    subject: 'Welcome',
    body: 'Hello',
    sent_at: '2025-01-01T00:00:00Z',
    tags: ['_type:welcome'],
    ...overrides,
  }) as unknown as Email;

const mountComponent = (email: Email) =>
  mount(EmailDialog, {
    global: {
      plugins: [i18n, Quasar],
      stubs: {
        FullDialog: FullDialogStub,
        DialogFooter: DialogFooterStub,
        FormBtn: FormBtnStub,
        MarkdownToastViewer: MarkdownToastViewerStub,
      },
    },
    props: {
      obj: email,
    },
  });

describe('EmailDialog.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    getMock.mockResolvedValue({ data: {} });
    postMock.mockReset();
    postMock.mockResolvedValue({ data: {} });
  });

  it('shows the Resend button when the email has been sent', async () => {
    const wrapper = mountComponent(baseEmail());
    await flushPromises();
    const btn = wrapper.find('.form-btn-stub');
    expect(btn.exists()).toBe(true);
    expect(btn.text()).toContain('Resend');
  });

  it('does not show the Resend button when the email is unsent', async () => {
    const wrapper = mountComponent(baseEmail({ sent_at: null as unknown as string }));
    await flushPromises();
    expect(wrapper.find('.form-btn-stub').exists()).toBe(false);
  });

  it('posts to the resend endpoint, notifies, and emits resent on success', async () => {
    postMock.mockResolvedValueOnce({ data: { id: 2 } });
    const wrapper = mountComponent(baseEmail());
    await flushPromises();

    await wrapper.find('.form-btn-stub').trigger('click');

    // confirm callback runs synchronously, triggering doResend
    expect(postMock).toHaveBeenCalledTimes(1);
    expect(postMock).toHaveBeenCalledWith('/api/v1/educations/1/projects/1/emails/1/resend/');

    // Wait for the promise chain to resolve
    await flushPromises();
    await nextTick();

    expect(notifySuccess).toHaveBeenCalledWith('Email resent');
    expect(wrapper.emitted('resent')).toBeTruthy();
  });

  it('notifies with a warning and does not emit resent on 409 conflict', async () => {
    postMock.mockRejectedValueOnce({ response: { status: 409 } });
    const wrapper = mountComponent(baseEmail());
    await flushPromises();

    await wrapper.find('.form-btn-stub').trigger('click');
    await flushPromises();
    await nextTick();

    expect(postMock).toHaveBeenCalledTimes(1);
    expect(notifyWarning).toHaveBeenCalledWith('A resend of this email is already queued');
    expect(wrapper.emitted('resent')).toBeFalsy();
  });
});
