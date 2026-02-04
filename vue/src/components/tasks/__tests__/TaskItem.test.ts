import { describe, it, expect } from 'vitest';
import { mount } from '@vue/test-utils';
import { Quasar } from 'quasar';
import TaskItem from '../TaskItem.vue';

describe('TaskItem.vue', () => {
  const mountComponent = (props = {}, slots = {}) => {
    return mount(TaskItem, {
      global: {
        plugins: [Quasar],
      },
      props: {
        title: 'Test Task',
        ...props,
      },
      slots,
    });
  };

  it('renders the title', () => {
    const wrapper = mountComponent({ title: 'My Important Task' });
    expect(wrapper.text()).toContain('My Important Task');
  });

  it('renders the CTA when provided', () => {
    const wrapper = mountComponent({ cta: 'Click here' });
    expect(wrapper.text()).toContain('Click here');
  });

  it('renders the icon when provided', () => {
    const wrapper = mountComponent({ icon: 'my_test_icon' });
    expect(wrapper.html()).toContain('my_test_icon');
  });

  it('formats and renders the deadline', () => {
    const deadline = '2023-10-25T14:30:00';
    // We assume formatDate works as intended (tested separately in utils)
    // We just check if it renders *something* related or the formatted string if we know the locale
    // Given 'dddd, YYYY-MM-DD HH:mm', it should contain '2023-10-25'
    const wrapper = mountComponent({ deadline });
    expect(wrapper.text()).toContain('2023-10-25');
  });

  it('applies bg-grey-1 class when completed', () => {
    const wrapper = mountComponent({ completed: true });
    expect(wrapper.find('.q-item').classes()).toContain('bg-grey-1');
    expect(wrapper.find('.q-item').classes()).not.toContain('bg-yellow-1');
  });

  it('applies bg-yellow-1 class when not completed', () => {
    const wrapper = mountComponent({ completed: false });
    expect(wrapper.find('.q-item').classes()).toContain('bg-yellow-1');
    expect(wrapper.find('.q-item').classes()).not.toContain('bg-grey-1');
  });

  it('renders slot content', () => {
    const wrapper = mountComponent({}, { default: '<div class="test-slot">Slot Content</div>' });
    expect(wrapper.find('.test-slot').exists()).toBe(true);
    expect(wrapper.text()).toContain('Slot Content');
  });
});
