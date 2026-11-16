import { beforeEach, describe, expect, it, vi } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';

import StudentForm from '../StudentForm.vue';
import { useStore } from '../../../store.js';
import messages from '@/locales';

vi.mock('@/axios.ts', () => ({
  api: { get: vi.fn().mockResolvedValue({ data: [] }), patch: vi.fn(), delete: vi.fn() },
}));

vi.mock('@/notify', () => ({
  notify: { success: vi.fn(), error: vi.fn(), apiError: vi.fn() },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages,
});

const InfoSheetViewStub = {
  props: ['data', 'form', 'variant'],
  template: '<div data-test="info-sheet-view" />',
};

const global = {
  plugins: [Quasar, i18n],
  stubs: {
    DialogForm: { template: '<div><slot name="tabs" /><slot name="page" /><slot name="footer" /></div>' },
    DialogFooter: { template: '<div><slot name="left" /><slot /></div>' },
    ReadonlyField: true,
    AddressCards: true,
    RemarksView: true,
    FormBtn: true,
    InfoSheetView: InfoSheetViewStub,
  },
};

function makeStudentUser(): StudentUser {
  return {
    id: 1,
    name: 'Student Name',
    email: 'student@example.com',
    rel_addresses: '/api/v1/rel/1/1/addresses/',
    student_set: [
      {
        id: 2,
        project: 3,
        number: '1',
        info_sheet: { voorkennis: 'iets' },
        rel_remarks: '',
        remark_count: 0,
        Project: { name: 'Project' },
        Track: { name: 'Track' },
        Block: { name: 'Block' },
      },
      {
        id: 9,
        project: 4,
        number: '1',
        info_sheet: { voorkennis: 'ander project' },
        rel_remarks: '',
        remark_count: 0,
      },
    ],
  } as unknown as StudentUser;
}

function seedStore(studentForm: CustomFormDefinition | null) {
  const store = useStore();
  store.projects = [{ id: 3, periods: [] } as unknown as Project];
  store.selectedProjectId = 3;
  store.education = {
    code: 'edu',
    configuration: { students: { form: studentForm } },
  } as unknown as Education;
}

function mountForm() {
  return mount(StudentForm, { props: { obj: makeStudentUser() }, global });
}

describe('StudentForm', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  it('offers the info sheet of the student when the education defines a student form', async () => {
    const form = { fieldsets: [] } as unknown as CustomFormDefinition;
    seedStore(form);

    const wrapper = mountForm();
    const tab = wrapper.findAll('.q-tab').find((node) => node.text() === 'Info sheet');

    expect(tab).toBeDefined();

    await tab!.trigger('click');
    await flushPromises();

    const infoSheet = wrapper.findComponent(InfoSheetViewStub);
    expect(infoSheet.exists()).toBe(true);
    expect(infoSheet.props('data')).toEqual({ voorkennis: 'iets' });
    expect(infoSheet.props('form')).toEqual(form);
    expect(infoSheet.props('variant')).toBe('office-student');
  });

  it('does not offer an info sheet when the education defines no student form', () => {
    seedStore(null);

    const wrapper = mountForm();

    expect(wrapper.findAll('.q-tab').find((node) => node.text() === 'Info sheet')).toBeUndefined();
    expect(wrapper.find('[data-test="info-sheet-view"]').exists()).toBe(false);
  });
});
