import { beforeEach, afterEach, describe, expect, it, vi, type Mock } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';

import { api } from '@/axios.ts';

import TasksPage from '../TasksPage.vue';
import { useStore } from '../../../store';

vi.mock('@/axios.ts', () => ({
  api: { get: vi.fn() },
}));

const NoTasksStub = { template: '<div class="no-tasks-stub" />' };
const QuestioningTaskListStub = { template: '<div class="questioning-tasks-stub" />' };
const SignatureTaskListStub = { template: '<div class="signature-tasks-stub" />' };
const QBtnStub = {
  props: ['label'],
  template: '<button class="q-btn-stub">{{ label }}</button>',
};

function mountPage() {
  return mount(TasksPage, {
    global: {
      mocks: { $t: (key: string) => key },
      stubs: {
        'q-spinner': { template: '<div class="q-spinner-stub" />' },
        'q-btn': QBtnStub,
        NoTasks: NoTasksStub,
        QuestioningTaskList: QuestioningTaskListStub,
        SignatureTaskList: SignatureTaskListStub,
      },
    },
  });
}

function seedStore({ withStudent = true, withTexts = false, withQuestioning = false } = {}): ReturnType<
  typeof useStore
> {
  const store = useStore();
  const project = { id: 7, name: 'Project', full_name: 'Education / Project' } as Project;
  const student = {
    id: 42,
    Project: project,
    rel_form_responses: '/api/v1/rel/35/42/form-responses/',
  } as unknown as Student;
  const education = {
    id: 1,
    code: 'test',
    short_name: 'test',
    office_email: 'office@example.com',
    configuration: {
      project_text_types: withTexts
        ? [{ code: 'agreement', title: { en: 'Agreement', nl: 'Akkoord' }, signature_required: true }]
        : [],
      students: { form: null },
      has_certificate: false,
    },
  } as unknown as EducationTiny;
  const texts = withTexts
    ? ([{ id: 10, code: 'agreement', title_en: 'Agreement', title_nl: 'Akkoord' }] as unknown as TextEntry[])
    : [];
  const questionings = withQuestioning
    ? ([{ id: 1, is_active: true, type: 'custom_form' }] as unknown as Questioning[])
    : [];

  store.setData(education, [project], withStudent ? [student] : [], project, texts, [], questionings, []);

  return store;
}

describe('studentArea TasksPage', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('shows a spinner while the student data is loading', () => {
    (api.get as Mock).mockReturnValue(new Promise(() => undefined));

    const store = seedStore();
    store.init();

    const wrapper = mountPage();

    expect(wrapper.find('.q-spinner-stub').exists()).toBe(true);
    expect(wrapper.find('[role="status"]').exists()).toBe(true);
  });

  it('retries and recovers from a failed load', async () => {
    (api.get as Mock).mockRejectedValue(new Error('offline'));

    const store = seedStore();
    await store.init();

    const wrapper = mountPage();

    expect(wrapper.find('[role="alert"]').text()).toContain('tasks.load_failed');
    expect(wrapper.find('.q-btn-stub').text()).toBe('tasks.retry');
    expect(wrapper.find('.no-tasks-stub').exists()).toBe(false);

    (api.get as Mock).mockResolvedValue({ data: [] });
    await wrapper.find('.q-btn-stub').trigger('click');
    await flushPromises();

    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
    expect(wrapper.find('.no-tasks-stub').exists()).toBe(true);
  });

  it('does not claim there are no tasks when only the signatures failed', async () => {
    (api.get as Mock).mockImplementation((url: string) => {
      if (url.includes('form-responses')) {
        return Promise.resolve({ data: [] });
      }
      return Promise.reject(new Error('offline'));
    });

    const store = seedStore();
    await store.init();

    const wrapper = mountPage();

    expect(wrapper.find('[role="alert"]').exists()).toBe(true);
    expect(wrapper.find('.no-tasks-stub').exists()).toBe(false);
  });

  it('does not show an interactive task list when the responses failed', async () => {
    (api.get as Mock).mockImplementation((url: string) => {
      if (url.includes('form-responses')) {
        return Promise.reject(new Error('offline'));
      }
      return Promise.resolve({ data: [] });
    });

    const store = seedStore({ withQuestioning: true });
    await store.init();

    const wrapper = mountPage();

    expect(wrapper.find('[role="alert"]').exists()).toBe(true);
    expect(wrapper.find('.questioning-tasks-stub').exists()).toBe(false);
  });

  it('shows the signature task and a retry banner when the responses fail', async () => {
    (api.get as Mock).mockImplementation((url: string) => {
      if (url.includes('form-responses')) {
        return Promise.reject(new Error('forbidden'));
      }
      return Promise.resolve({ data: [] });
    });

    const store = seedStore({ withTexts: true });
    await store.init();

    const wrapper = mountPage();

    expect(wrapper.find('.signature-tasks-stub').exists()).toBe(true);
    expect(wrapper.find('[role="alert"]').text()).toContain('tasks.load_failed');
  });

  it('shows the tasks when the student data has loaded', async () => {
    (api.get as Mock).mockResolvedValue({ data: [] });

    const store = seedStore();
    await store.init();

    const wrapper = mountPage();

    expect(wrapper.find('.no-tasks-stub').exists()).toBe(true);
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
  });

  it('shows an error when no student record is available', async () => {
    (api.get as Mock).mockResolvedValue({ data: [] });

    const store = seedStore({ withStudent: false });
    await store.init();

    const wrapper = mountPage();

    expect(wrapper.find('[role="alert"]').text()).toBe('tasks.load_failed');
    expect(wrapper.find('.q-spinner-stub').exists()).toBe(false);
  });
});
