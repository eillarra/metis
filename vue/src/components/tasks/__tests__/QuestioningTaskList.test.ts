import { describe, it, expect } from 'vitest';
import { mount } from '@vue/test-utils';
import { createI18n } from 'vue-i18n';
import QuestioningTaskList from '../QuestioningTaskList.vue';

// i18n
const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: { questioning: 'Tasks' },
  },
} as any);

// Stubs
const QuestioningInfoSheetStub = {
  template: '<div class="info-sheet-stub">Info Sheet</div>',
  props: ['questioning'],
};

const QuestioningTaskItemStub = {
  template: '<div class="task-item-stub">Task Item</div>',
  props: ['questioning'],
};

describe('QuestioningTaskList.vue', () => {
  const defaultProps = {
    student: { id: 1 },
    modelValue: [],
    questionings: [],
  };

  const mountComponent = (questionings: any[]) => {
    return mount(QuestioningTaskList, {
      global: {
        plugins: [i18n],
        stubs: {
          QuestioningInfoSheet: QuestioningInfoSheetStub,
          QuestioningTaskItem: QuestioningTaskItemStub,
          QList: { template: '<div><slot /></div>' },
          QItemLabel: { template: '<div><slot /></div>' },
        },
      },
      props: {
        ...defaultProps,
        questionings,
      } as any,
    });
  };

  it('renders nothing if no questionings', () => {
    const wrapper = mountComponent([]);
    expect(wrapper.text()).toBe('');
  });

  it('renders list header if questionings exist', () => {
    const wrapper = mountComponent([{ id: 1, type: 'other' }]);
    expect(wrapper.text()).toContain('Tasks');
  });

  it('renders info sheet for student_information type', () => {
    const wrapper = mountComponent([{ id: 1, type: 'student_information' }]);
    expect(wrapper.find('.info-sheet-stub').exists()).toBe(true);
    expect(wrapper.find('.task-item-stub').exists()).toBe(false);
  });

  it('renders task item for other types', () => {
    const wrapper = mountComponent([{ id: 1, type: 'normal_quest' }]);
    expect(wrapper.find('.info-sheet-stub').exists()).toBe(false);
    expect(wrapper.find('.task-item-stub').exists()).toBe(true);
  });

  it('renders mixed list', () => {
    const wrapper = mountComponent([
      { id: 1, type: 'student_information' },
      { id: 2, type: 'normal_quest' },
    ]);
    expect(wrapper.findAll('.info-sheet-stub')).toHaveLength(1);
    expect(wrapper.findAll('.task-item-stub')).toHaveLength(1);
  });
});
