import { beforeEach, describe, expect, it, vi } from 'vitest';
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';

import TasksPage from '../TasksPage.vue';
import { useStore } from '../../../store';

vi.mock('vue-i18n', () => ({
  useI18n: () => ({ t: (key: string) => key }),
}));

const QuestioningTaskBoxStub = {
  name: 'QuestioningTaskBox',
  props: ['modelValue', 'project', 'projectPlace', 'questionings'],
  emits: ['update:modelValue'],
  template: '<div class="questioning-tasks-stub" />',
};

const OtherTaskBoxStub = {
  name: 'OtherTaskBox',
  template: '<div class="other-tasks-stub"><slot /></div>',
};

const TaskItemStub = {
  name: 'TaskItem',
  props: ['icon', 'title', 'cta'],
  template: '<div class="task-item-stub" />',
};

const NoTasksStub = {
  name: 'NoTasks',
  template: '<div class="no-tasks-stub" />',
};

function mountPage() {
  return mount(TasksPage, {
    global: {
      mocks: { $t: (key: string) => key, $router: { push: vi.fn() } },
      stubs: {
        QuestioningTaskBox: QuestioningTaskBoxStub,
        OtherTaskBox: OtherTaskBoxStub,
        TaskItem: TaskItemStub,
        NoTasks: NoTasksStub,
      },
    },
  });
}

function seedStore({ admin }: { admin: boolean }) {
  const store = useStore();

  store.setData(
    {} as EducationTiny,
    [],
    {
      contacts: admin ? [{ user: { id: 1 }, is_admin: true }] : [],
      phone_numbers: [{ id: 1 }],
      addresses: [],
    } as unknown as Place,
    [],
    [],
    [],
    1,
  );
}

describe('placeOffice TasksPage', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it('shows the no-tasks message to a non-admin contact', () => {
    seedStore({ admin: false });

    const wrapper = mountPage();

    expect(wrapper.findComponent(NoTasksStub).exists()).toBe(true);
    expect(wrapper.findComponent(OtherTaskBoxStub).exists()).toBe(false);
  });

  it('shows the missing-address task to a place admin', () => {
    seedStore({ admin: true });

    const wrapper = mountPage();

    expect(wrapper.findComponent(NoTasksStub).exists()).toBe(false);
    expect(wrapper.findComponent(OtherTaskBoxStub).exists()).toBe(true);
    expect(
      wrapper.findAllComponents(TaskItemStub).some((item) => item.props('title') === 'tasks.place.missing_address.cta'),
    ).toBe(true);
  });
});
