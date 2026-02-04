import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mount } from '@vue/test-utils';
import { createI18n } from 'vue-i18n';
import QuestioningTaskItem from '../QuestioningTaskItem.vue';

// Mock I18n
const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      'tasks.student.test_type.cta': 'Do Task',
    },
  },
} as any);

// Mock Axios
const mockApi = vi.hoisted(() => ({
  get: vi.fn(),
}));
vi.mock('@/axios', () => ({
  api: mockApi,
}));

// Mock Composables
vi.mock('@/composables/questionings', () => ({
  useFormDefinition: () => ({
    formTitle: 'Task Title',
    taskCta: 'Task CTA',
  }),
}));

// Mock Inertia - usePage is used for props
vi.mock('@inertiajs/vue3', () => ({
  usePage: () => ({
    props: {
      skip_place_ids: [],
      discipline_ids: [],
    },
  }),
}));

// Mock Child Components
const TaskItemStub = {
  template: `
        <div class="task-item-stub" @click="$emit('click')">
            <span class="title">{{ title }}</span>
            <span class="cta">{{ cta }}</span>
            <span class="status">{{ completed ? 'Done' : 'Todo' }}</span>
            <slot />
        </div>
    `,
  props: ['title', 'cta', 'completed', 'icon', 'deadline'],
};

const CustomFormStub = {
  template: '<div class="custom-form-stub"></div>',
  props: ['modelValue', 'apiEndpoint', 'questioning'],
};

const TopsFormStub = {
  template: '<div class="tops-form-stub"></div>',
  props: ['modelValue', 'apiEndpoint', 'questioning', 'projectPlaces'],
};

describe('QuestioningTaskItem.vue', () => {
  const student = { rel_form_responses: '/api/responses' };
  const questioning = {
    id: 1,
    type: 'test_type',
    form_definition: {},
    end_at: '2023-12-31',
    self: '/api/questioning/1/',
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  const mountComponent = (modelValue: any[] = [], currentQuestioning = questioning) => {
    return mount(QuestioningTaskItem, {
      global: {
        plugins: [i18n],
        stubs: {
          TaskItem: TaskItemStub,
          CustomForm: CustomFormStub,
          TopsForm: TopsFormStub,
          QDialog: { template: '<div v-if="modelValue"><slot /></div>', props: ['modelValue'] },
        },
      },
      props: {
        modelValue,
        student: student as any,
        questioning: currentQuestioning as any,
      },
    });
  };

  it('renders task info from composable', () => {
    const wrapper = mountComponent();
    expect(wrapper.find('.title').text()).toBe('Task Title');
    expect(wrapper.find('.cta').text()).toBe('Task CTA');
  });

  it('shows completed status if response exists', () => {
    const wrapper = mountComponent([{ questioning: 1, id: 100 } as any]);
    expect(wrapper.find('.status').text()).toBe('Done');
  });

  it('shows todo status if response missing', () => {
    const wrapper = mountComponent([]);
    expect(wrapper.find('.status').text()).toBe('Todo');
  });

  it('opens dialog on click', async () => {
    const wrapper = mountComponent();
    await wrapper.find('.task-item-stub').trigger('click');

    // QDialog v-if="questioning && responses" and v-model="dialogVisible"
    // Since we stubbed QDialog to render if modelValue is true:
    expect(wrapper.find('.custom-form-stub').exists()).toBe(true);
  });

  it('renders CustomForm for standard questioning', async () => {
    const wrapper = mountComponent();
    await wrapper.find('.task-item-stub').trigger('click');
    expect(wrapper.find('.custom-form-stub').exists()).toBe(true);
    expect(wrapper.find('.tops-form-stub').exists()).toBe(false);
  });

  it('renders TopsForm for tops questioning', async () => {
    const topsQuestioning = { ...questioning, type: 'student_tops' };
    mockApi.get.mockResolvedValue({ data: [] }); // Fetch places

    const wrapper = mountComponent([], topsQuestioning);
    await wrapper.find('.task-item-stub').trigger('click');

    expect(wrapper.find('.tops-form-stub').exists()).toBe(true);
    expect(wrapper.find('.custom-form-stub').exists()).toBe(false);
  });

  it('fetches project places for tops form when opened', async () => {
    const topsQuestioning = { ...questioning, type: 'student_tops' };
    const places = [{ id: 1 }];
    mockApi.get.mockResolvedValue({ data: places });

    const wrapper = mountComponent([], topsQuestioning);
    await wrapper.find('.task-item-stub').trigger('click');

    expect(mockApi.get).toHaveBeenCalledWith(topsQuestioning.self + 'options/');

    // Check if data passed to TopsForm
    // We need to wait for promise to resolve
    await new Promise(process.nextTick);
    await wrapper.vm.$nextTick();

    const topsForm = wrapper.findComponent(TopsFormStub);
    expect(topsForm.props('projectPlaces')).toEqual(places);
  });
});
