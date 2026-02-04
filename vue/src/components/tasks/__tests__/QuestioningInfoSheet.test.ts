import { describe, it, expect, vi } from 'vitest';
import { mount } from '@vue/test-utils';
import { Quasar } from 'quasar';
import QuestioningInfoSheet from '../QuestioningInfoSheet.vue';
import TaskItem from '../TaskItem.vue';

// Mock TaskItem to avoid testing it again and focus on props passed to it
// Check if I should mock it. "We test behavior".
// If I don't mock it, I'm integrating.
// Given it's a small component, I can let it render or stub it.
// Stubbing is cleaner for verifying props passed to it.

// Mock icons
vi.mock('@/icons', () => ({
  iconInfoSheet: 'info_icon',
}));

const mockPush = vi.fn();
vi.mock('vue-router', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

describe('QuestioningInfoSheet.vue', () => {
  const mockQuestioning = {
    id: 1,
    type: 'tops',
    end_at: '2023-12-31T23:59:59',
    form_definition: {
      title: { en: 'Info Sheet Title' },
      task_cta: { en: 'Fill it out' },
    },
  } as unknown as Questioning;

  const mountComponent = (props = {}) => {
    return mount(QuestioningInfoSheet, {
      global: {
        plugins: [Quasar],
        stubs: {
          TaskItem: {
            name: 'TaskItem',
            template: '<div class="task-item-stub" @click="$emit(\'click\')"></div>',
            props: ['title', 'cta', 'deadline', 'completed', 'icon'],
          },
        },
        mocks: {
          $t: (key: string) => key,
          $lang: 'en',
        },
      },
      props: {
        questioning: mockQuestioning,
        responses: [],
        ...props,
      },
    });
  };

  it('passes correct props to TaskItem when no response', () => {
    const wrapper = mountComponent();

    // Check attributes/props passed to stub.
    // Vue Test Utils passes props to stubs as attributes if simple, or we can access component instance if it existed.
    // Using `wrapper.findComponent` is safer.
    const taskItemComp = wrapper.findComponent(TaskItem);

    expect(taskItemComp.props('title')).toBe('Info Sheet Title');
    expect(taskItemComp.props('cta')).toBe('Fill it out');
    expect(taskItemComp.props('deadline')).toBe(mockQuestioning.end_at);
    expect(taskItemComp.props('completed')).toBe(false);
    expect(taskItemComp.props('icon')).toBe('info_icon');
  });

  it('passes completed=true when response exists', () => {
    const responses = [{ questioning: 1, id: 100 }];
    const wrapper = mountComponent({ responses });
    const taskItemComp = wrapper.findComponent(TaskItem);
    expect(taskItemComp.props('completed')).toBe(true);
  });

  it('navigates to infoSheet on click', async () => {
    const wrapper = mountComponent();
    await wrapper.find('.task-item-stub').trigger('click');
    expect(mockPush).toHaveBeenCalledWith({ name: 'infoSheet' });
  });

  it('uses fallback title and CTA', () => {
    const questioning = { ...mockQuestioning, form_definition: {} };
    const wrapper = mountComponent({ questioning });
    const taskItemComp = wrapper.findComponent(TaskItem);
    expect(taskItemComp.props('title')).toBe('Infofiche');
    expect(taskItemComp.props('cta')).toBe('tasks.student.tops.cta'); // Mock returns key
  });
});
