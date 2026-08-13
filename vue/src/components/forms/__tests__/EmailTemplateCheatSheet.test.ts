import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mount } from '@vue/test-utils';
import { Quasar } from 'quasar';
import { createI18n } from 'vue-i18n';

import EmailTemplateCheatSheet from '../EmailTemplateCheatSheet.vue';

vi.mock('quasar', async () => {
  const actual = await vi.importActual<typeof import('quasar')>('quasar');
  return {
    ...actual,
    copyToClipboard: vi.fn().mockResolvedValue(undefined),
  };
});

vi.mock('@/notify', () => ({
  notify: {
    info: vi.fn(),
    error: vi.fn(),
  },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      'cheat_sheet.title': 'Cheat sheet',
      'cheat_sheet.hint': 'Tags reflect the selected project.',
      'cheat_sheet.general_tags': 'General tags',
      'cheat_sheet.project_file_types': 'Project file types',
      'cheat_sheet.places_file_types': 'Places file types',
      'cheat_sheet.document_types': 'Document types',
      'cheat_sheet.tag.user.first_name': 'Recipient first name',
      'cheat_sheet.tag.user.name': 'Recipient name',
      'cheat_sheet.tag.user.email': 'Recipient email',
      'cheat_sheet.tag.student.name': 'Student name',
      'cheat_sheet.tag.internship.start_date': 'Internship start date',
      'cheat_sheet.tag.internship.end_date': 'Internship end date',
      'cheat_sheet.tag.internship.block_name': 'Internship block name',
      'cheat_sheet.tag.project.name': 'Project name',
      'cheat_sheet.tag.project.full_name': 'Project full name',
      'cheat_sheet.tag.place.name': 'Place name',
      'cheat_sheet.tag.education.short_name': 'Education short name',
      'cheat_sheet.tag.evaluation.name': 'Evaluation name',
      'cheat_sheet.tag.questioning.end_at': 'Questioning end date',
      'cheat_sheet.tag.form_url': 'Form URL',
      'cheat_sheet.tag.confirm_uptodate_url': 'Up-to-date confirmation URL',
      'cheat_sheet.tag.base_url': 'Base URL',
      copied_to_clipboard: 'Copied to clipboard',
      'shared_files.copy_failed': 'Copy failed',
    },
  },
});

const mockProject = {
  configuration: {
    file_types: [{ code: 'stagegids', title: { en: 'Stage guide', nl: 'Stadegids' } }],
    places: {
      file_types: [{ code: 'risicoanalyse', title: { en: 'Risk analysis', nl: 'Risicoanalyse' } }],
    },
  },
  document_types: [
    {
      id: 1,
      project: 1,
      period: 1,
      track: 1,
      code: 'CERTIFICATE',
      name: 'Certificate',
      accept: '.pdf',
      deadline: null,
      number_of_files: 1,
    },
  ],
} as unknown as Project;

const mountComponent = (props: { project?: Project | undefined } = {}) => {
  return mount(EmailTemplateCheatSheet, {
    global: {
      plugins: [Quasar, i18n],
    },
    props,
  });
};

describe('EmailTemplateCheatSheet.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders general tags when no project is provided', () => {
    const wrapper = mountComponent({ project: undefined });
    const text = wrapper.text();
    expect(text).toContain('{{ user.first_name }}');
    expect(text).toContain('{{ base_url }}');
    // Project-specific sections are not rendered.
    expect(text).not.toContain('get_shared_url_stagegids');
    expect(text).not.toContain('get_shared_document_url_CERTIFICATE');
  });

  it('renders project file types, places file types, and document types from the project', () => {
    const wrapper = mountComponent({ project: mockProject });
    const text = wrapper.text();
    // Project file types -> project.get_shared_url_*
    expect(text).toContain('{{ project.get_shared_url_stagegids }}');
    // Places file types -> internship.get_shared_url_*
    expect(text).toContain('{{ internship.get_shared_url_risicoanalyse }}');
    // Document types -> internship.get_shared_document_url_*
    expect(text).toContain('{{ internship.get_shared_document_url_CERTIFICATE }}');
  });

  it('hides project-specific sections when project has no file types or document types', () => {
    const emptyProject = {
      configuration: { file_types: [], places: { file_types: [] } },
      document_types: [],
    } as unknown as Project;
    const wrapper = mountComponent({ project: emptyProject });
    const text = wrapper.text();
    expect(text).toContain('{{ user.first_name }}');
    expect(text).not.toContain('get_shared_url_');
    expect(text).not.toContain('get_shared_document_url_');
  });

  it('filters general tags by contextSchema.available_keys', () => {
    // internship schema: no form_url, no education; has user/internship/project/place.
    const schema: EmailContextSchema = {
      kind: 'internship.approve',
      available_keys: ['internship', 'student', 'user', 'project', 'place', 'period', 'base_url'],
      required_keys: ['internship', 'user'],
    };
    const wrapper = mountComponent({ project: mockProject, contextSchema: schema });
    const text = wrapper.text();
    // available keys shown
    expect(text).toContain('{{ user.first_name }}');
    expect(text).toContain('{{ internship.start_date }}');
    expect(text).toContain('{{ internship.block_name }}');
    // form_url / education not in available_keys -> filtered out
    expect(text).not.toContain('{{ form_url }}');
    expect(text).not.toContain('{{ education.short_name }}');
  });

  it('shows project file types when project is in available_keys', () => {
    const schema: EmailContextSchema = {
      kind: 'plan.students',
      available_keys: ['project', 'user', 'student', 'base_url'],
      required_keys: ['user'],
    };
    const wrapper = mountComponent({ project: mockProject, contextSchema: schema });
    const text = wrapper.text();
    // project file types shown
    expect(text).toContain('{{ project.get_shared_url_stagegids }}');
    // internship not in available_keys -> internship file types / document types hidden
    expect(text).not.toContain('{{ internship.get_shared_url_risicoanalyse }}');
    expect(text).not.toContain('{{ internship.get_shared_document_url_CERTIFICATE }}');
  });

  it('shows both project and internship file types when both keys are available', () => {
    // internship template has both project and internship in available_keys.
    const schema: EmailContextSchema = {
      kind: 'internship.approve',
      available_keys: ['internship', 'student', 'user', 'project', 'place', 'period', 'base_url'],
      required_keys: ['internship', 'user'],
    };
    const wrapper = mountComponent({ project: mockProject, contextSchema: schema });
    const text = wrapper.text();
    expect(text).toContain('{{ project.get_shared_url_stagegids }}');
    expect(text).toContain('{{ internship.get_shared_url_risicoanalyse }}');
    expect(text).toContain('{{ internship.get_shared_document_url_CERTIFICATE }}');
  });

  it('hides all file-type sections when neither project nor internship is available', () => {
    const schema: EmailContextSchema = {
      kind: 'automate.emails.bouncing',
      available_keys: ['contact', 'place', 'user', 'education', 'base_url'],
      required_keys: ['contact'],
    };
    const wrapper = mountComponent({ project: mockProject, contextSchema: schema });
    const text = wrapper.text();
    expect(text).not.toContain('get_shared_url_');
    expect(text).not.toContain('get_shared_document_url_');
  });

  it('orders general tags education > project > internship > place > student/user > urls', () => {
    const wrapper = mountComponent({ project: undefined });
    const rows = wrapper.findAll('.cheat-sheet__row');
    const tags = rows.map((r) => r.find('code').text());
    const eduIdx = tags.indexOf('{{ education.short_name }}');
    const projIdx = tags.indexOf('{{ project.name }}');
    const internIdx = tags.indexOf('{{ internship.start_date }}');
    const placeIdx = tags.indexOf('{{ place.name }}');
    const userIdx = tags.indexOf('{{ user.first_name }}');
    const urlIdx = tags.indexOf('{{ base_url }}');
    expect(eduIdx).toBeLessThan(projIdx);
    expect(projIdx).toBeLessThan(internIdx);
    expect(internIdx).toBeLessThan(placeIdx);
    expect(placeIdx).toBeLessThan(userIdx);
    expect(userIdx).toBeLessThan(urlIdx);
  });

  it('copies a tag to clipboard and notifies on click', async () => {
    const { copyToClipboard } = await import('quasar');
    const { notify } = await import('@/notify');
    const wrapper = mountComponent({ project: mockProject });
    const rows = wrapper.findAll('.cheat-sheet__row');
    // Click the first general tag row (education.short_name after reordering).
    await rows[0].trigger('click');
    expect(copyToClipboard).toHaveBeenCalledWith('{{ education.short_name }}');
    expect(notify.info).toHaveBeenCalled();
  });
});
