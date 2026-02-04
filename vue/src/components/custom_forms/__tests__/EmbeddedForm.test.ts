import { describe, it, expect, vi } from 'vitest';
import { mount } from '@vue/test-utils';
import { createI18n } from 'vue-i18n';
import EmbeddedForm from '../EmbeddedForm.vue';

// Mock i18n
const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {},
  },
} as any);

// Mock composables
vi.mock('@/composables/questionings', () => ({
  useFormDefinition: () => ({
    formTitle: 'Test Form',
    formDescription: 'Form description',
    taskCta: null,
    triageQuestion: null,
  }),
}));

// Mock CustomFormFields to verify props
const CustomFormFieldsStub = {
  template: '<div class="custom-form-fields-stub" />',
  props: ['modelValue', 'definition', 'description', 'disable'],
  emits: ['update:modelValue', 'update:isValid', 'update:pendingFields'],
};

describe('EmbeddedForm.vue', () => {
  const definition = { fieldsets: [] };
  const mountComponent = (modelValue = {}) => {
    return mount(EmbeddedForm, {
      global: {
        plugins: [i18n],
        stubs: {
          CustomFormFields: CustomFormFieldsStub,
        },
      },
      props: {
        formDefinition: definition,
        modelValue,
      },
    });
  };

  it('passes definition and description to CustomFormFields', () => {
    const wrapper = mountComponent();
    const child = wrapper.findComponent(CustomFormFieldsStub);

    expect(child.props('definition')).toEqual(definition);
    expect(child.props('description')).toBe('Form description');
  });

  it('passes disable prop', async () => {
    const wrapper = mountComponent();
    const child = wrapper.findComponent(CustomFormFieldsStub);
    expect(child.props('disable')).toBe(false);

    await wrapper.setProps({ disable: true });
    expect(child.props('disable')).toBe(true);
  });

  it('syncs modelValue with child', async () => {
    const wrapper = mountComponent({ foo: 'bar' });
    const child = wrapper.findComponent(CustomFormFieldsStub);

    expect(child.props('modelValue')).toEqual({ foo: 'bar' });

    // Emit update from child
    await child.vm.$emit('update:modelValue', { foo: 'baz' });

    // Check emission from parent
    const emitted = wrapper.emitted('update:modelValue');
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toEqual({ foo: 'baz' });
  });

  it('emits validation events', async () => {
    const wrapper = mountComponent();
    const child = wrapper.findComponent(CustomFormFieldsStub);

    await child.vm.$emit('update:isValid', true);
    expect(wrapper.emitted('update:isValid')![0][0]).toBe(true);

    await child.vm.$emit('update:pendingFields', ['Field 1']);
    expect(wrapper.emitted('update:pendingFields')![0][0]).toEqual(['Field 1']);
  });
});
