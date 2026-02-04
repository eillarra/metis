import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { mount } from '@vue/test-utils';
import { Quasar } from 'quasar';
import FormBtn from '../FormBtn.vue';

describe('FormBtn.vue', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  const mountComponent = (props = {}, attrs = {}) => {
    return mount(FormBtn, {
      global: {
        plugins: [Quasar],
      },
      props: {
        ...props,
      },
      attrs: {
        label: 'My Button',
        ...attrs,
      },
    });
  };

  it('renders q-btn with passed attributes', () => {
    const wrapper = mountComponent({}, { color: 'primary' });
    const btn = wrapper.find('.q-btn');
    expect(btn.exists()).toBe(true);
    expect(btn.text()).toContain('My Button');
    expect(btn.classes()).toContain('bg-primary');
  });

  it('emits click event when clicked', async () => {
    const wrapper = mountComponent();
    await wrapper.find('.q-btn').trigger('click');
    expect(wrapper.emitted('click')).toBeTruthy();
    expect(wrapper.emitted('click')).toHaveLength(1);
  });

  it('does not emit click when disabled prop is true', async () => {
    const wrapper = mountComponent({ disabled: true });
    // q-btn with disabled attribute usually has pointer-events: none, but test utils might bypass.
    // However, the component logic checks props.disabled in handleClick ONLY if the click manages to trigger.
    // BUT q-btn disabled state prevents click events usually.
    // Let's check if q-btn has disabled attribute.
    const btn = wrapper.find('.q-btn');
    // Quasar q-btn renders <button disabled="..."> if disabled.
    expect(btn.attributes('disabled')).toBeDefined(); // Or check specific value depending on impl

    // Attempt triggering click on wrapper?
    // If button is disabled, standard DOM event might not fire.
    // But if we force trigger...
    await btn.trigger('click');
    // If q-btn handles it, it might not emit.
    // Also our logic checks for it?
    // In template: :disabled="disabled...". q-btn respects this.
    // In code: handleClick checks it too.

    expect(wrapper.emitted('click')).toBeFalsy();
  });

  it('does not emit click when loading prop is true', async () => {
    const wrapper = mountComponent({ loading: true });
    // QBtn with loading usually disables clicks.
    await wrapper.find('.q-btn').trigger('click');
    expect(wrapper.emitted('click')).toBeFalsy();
  });

  it('sets internal loading and prevents double clicks', async () => {
    const wrapper = mountComponent();
    const btn = wrapper.find('.q-btn');

    // First click
    await btn.trigger('click');
    expect(wrapper.emitted('click')).toHaveLength(1);

    // Internal loading should be true now.
    // But since it's an internal ref not exposed, we can only test via side effects (e.g. loading spinner visible, or second click ignored).
    // The q-btn should show loading state.
    // QBtn puts 'q-btn--loading' class or internal structure for loading.
    // But wait, update is async.

    // Second click immediately
    await btn.trigger('click');
    // Should be ignored
    expect(wrapper.emitted('click')).toHaveLength(1);

    // After timeout
    vi.advanceTimersByTime(100);
    // Needed to wait for Vue reactivity?
    // internalLoading sets false.
    await wrapper.vm.$nextTick();

    // Third click
    await btn.trigger('click');
    expect(wrapper.emitted('click')).toHaveLength(2);
  });
});
