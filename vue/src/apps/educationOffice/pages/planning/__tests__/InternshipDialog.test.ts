import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';

import InternshipDialog from '../InternshipDialog.vue';
import ReadonlyField from '@/components/forms/ReadonlyField.vue';
import messages from '@/locales';

vi.mock('@/axios.ts', () => ({
  api: {
    get: vi.fn().mockResolvedValue({ data: {} }),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock('@/notify', () => ({
  notify: { success: vi.fn(), apiError: vi.fn(), warning: vi.fn(), info: vi.fn() },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: { en: messages.en },
});

const global = {
  plugins: [i18n, Quasar],
  stubs: {
    FullDialog: {
      props: ['title'],
      template:
        '<div data-test="full-dialog" :data-title="title"><slot name="menu" /><slot name="page" /><slot name="footer" /></div>',
    },
    DialogFooter: { template: '<div><slot name="left" /><slot /></div>' },
    BreaksList: true,
    DateSelect: true,
    DisciplineSelect: true,
    EmailsView: true,
    EvaluationsView: true,
    FilesView: true,
    FormBtn: true,
    InternshipActions: true,
    InternshipHistory: true,
    MentorsView: true,
    PeriodSelect: true,
    PlaceBox: true,
    SupervisorsView: true,
    TimesheetsView: true,
    UpdatedByView: true,
  },
};

function makeInternship(overrides: Partial<Internship> = {}): Internship {
  return {
    id: 1,
    self: '/api/v1/projects/1/internships/1/',
    student: 10,
    track: 2,
    discipline: 1,
    start_date: '2026-01-01',
    end_date: '2026-02-01',
    breaks: [],
    config: {},
    Student: { User: { name: 'Student Name', email: 'jane.doe@example.com' } },
    Discipline: { name: 'Nursing' },
    Place: { name: 'Place C' },
    ...overrides,
  } as unknown as Internship;
}

function fieldByLabel(wrapper: VueWrapper, label: string) {
  return wrapper.findAllComponents(ReadonlyField).find((field) => field.props('label') === i18n.global.t(label));
}

function dialogTitle(wrapper: VueWrapper) {
  return wrapper.get('[data-test="full-dialog"]').attributes('data-title');
}

async function mountDialog(internship: Internship) {
  const wrapper = mount(InternshipDialog, { props: { obj: internship }, global });
  await flushPromises();
  return wrapper;
}

describe('educationOffice InternshipDialog', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it('renders an internship whose student was deleted', async () => {
    // Regression METIS-FRONTEND-7E: deleting the student of an internship sets `student` to null
    // (InternshipActions), and the store maps that to `Student: undefined`. The info tab crashed
    // on `Student.User.email` and the title rendered "undefined".
    const wrapper = await mountDialog(makeInternship({ student: null, Student: undefined }));

    expect(fieldByLabel(wrapper, 'student')?.props('value')).toBe('-');
    expect(fieldByLabel(wrapper, 'field.email')?.props('value')).toBe('-');
    expect(dialogTitle(wrapper)).toBe('Place C (Nursing)');
  });

  it('renders the student email and title when a student is linked', async () => {
    const wrapper = await mountDialog(makeInternship());

    expect(fieldByLabel(wrapper, 'student')?.props('value')).toBe('Student Name');
    expect(fieldByLabel(wrapper, 'field.email')?.props('value')).toBe('jane.doe@example.com');
    expect(dialogTitle(wrapper)).toBe('Student Name - Place C (Nursing)');
  });
});
