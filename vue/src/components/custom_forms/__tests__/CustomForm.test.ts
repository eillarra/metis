import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mount } from '@vue/test-utils';
import { createI18n } from 'vue-i18n';
import CustomForm from '../CustomForm.vue';

// Mock i18n
const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      'form.saved': 'Form saved',
      'form.updated': 'Form updated',
      'form.save': 'Save',
      'form.update': 'Update',
      'form.pending_fields': 'Pending fields',
    },
  },
} as any);

// Mock Axios
const mockApi = vi.hoisted(() => ({
  post: vi.fn(),
  put: vi.fn(),
}));
vi.mock('@/axios', () => ({
  api: mockApi,
}));

vi.mock('@/notify', () => ({
  notify: { success: vi.fn() },
}));

// Mock composables
vi.mock('@/composables/questionings', () => ({
  useFormDefinition: () => ({
    formTitle: 'Test Form',
    formDescription: { value: 'See [[PDF]({{ questioning.get_places_pdf }})]' },
  }),
}));

// Mock child components
const CustomFormFieldsStub = {
  template: '<div class="custom-form-fields-stub" />',
  props: ['modelValue', 'definition', 'description', 'disable'],
  emits: ['update:modelValue', 'update:isValid', 'update:pendingFields'],
};

const FormBtnStub = {
  template: '<button @click="$emit(\'click\')" :disabled="disable">{{ label }}</button>',
  props: ['disable', 'label', 'loading'],
};

describe('CustomForm.vue', () => {
  const definition = { fieldsets: [] };
  const questioning = {
    id: 1,
    form_definition: definition,
    places_pdf: '/nl/stages/audio/files/p/42/project_place_information.pdf',
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  const mountComponent = (modelValue: any[] = [], props = {}) => {
    return mount(CustomForm, {
      global: {
        plugins: [i18n],
        stubs: {
          CustomFormFields: CustomFormFieldsStub,
          FullDialog: { template: '<div><slot name="page" /><slot name="footer" /></div>' },
          DialogFooter: { template: '<div><slot name="left" /><slot /></div>' },
          FormBtn: FormBtnStub,
          QChip: true,
        },
      },
      props: {
        apiEndpoint: '/api/responses',
        questioning: questioning as any,
        modelValue,
        ...props,
      },
    });
  };

  it('renders save button for new response', () => {
    const wrapper = mountComponent([]);
    const btn = wrapper.findComponent(FormBtnStub);
    expect(btn.props('label')).toBe('Save');
  });

  it('resolves the places PDF token before passing the description to the fields', () => {
    const wrapper = mountComponent([]);
    const child = wrapper.findComponent(CustomFormFieldsStub);

    expect(child.props('description')).toBe('See [[PDF](/nl/stages/audio/files/p/42/project_place_information.pdf)]');
  });

  it('renders update button for existing response', () => {
    const wrapper = mountComponent([{ id: 100, questioning: 1, data: { foo: 'bar' }, self: '/api/100' } as any]);
    const btn = wrapper.findComponent(FormBtnStub);
    expect(btn.props('label')).toBe('Update');
  });

  it('disables button when form is invalid', async () => {
    const wrapper = mountComponent();
    const child = wrapper.findComponent(CustomFormFieldsStub);

    // Initial state is invalid (false)
    const btn = wrapper.findComponent(FormBtnStub);
    expect(btn.props('disable')).toBe(true);

    // Make valid
    await child.vm.$emit('update:isValid', true);
    expect(btn.props('disable')).toBe(false);
  });

  it('shows pending fields', async () => {
    const wrapper = mountComponent();
    const child = wrapper.findComponent(CustomFormFieldsStub);

    await child.vm.$emit('update:pendingFields', ['Field A', 'Field B']);
    expect(wrapper.text()).toContain('Pending fields:');
    expect(wrapper.text()).toContain('Field A');
    expect(wrapper.text()).toContain('Field B');
  });

  it('saves new response', async () => {
    const wrapper = mountComponent();
    const child = wrapper.findComponent(CustomFormFieldsStub);

    // Make valid and set data
    await child.vm.$emit('update:modelValue', { answer: '42' });
    await child.vm.$emit('update:isValid', true);

    mockApi.post.mockResolvedValue({ data: { id: 101, questioning: 1, data: { answer: '42' } } });

    await wrapper.find('button').trigger('click');

    expect(mockApi.post).toHaveBeenCalledWith('/api/responses', {
      data: { answer: '42' },
      questioning: 1,
    });

    // Should emit update to parent
    expect(wrapper.emitted('update:modelValue')).toBeTruthy();
  });

  it('updates existing response', async () => {
    const wrapper = mountComponent([{ id: 100, questioning: 1, data: { answer: '41' }, self: '/api/100' } as any]);
    const child = wrapper.findComponent(CustomFormFieldsStub);

    // Change data
    await child.vm.$emit('update:modelValue', { answer: '42' });
    await child.vm.$emit('update:isValid', true);

    mockApi.put.mockResolvedValue({ data: { id: 100, questioning: 1, data: { answer: '42' } } });

    await wrapper.find('button').trigger('click');

    expect(mockApi.put).toHaveBeenCalledWith('/api/100', {
      data: { answer: '42' },
      questioning: 1,
    });
  });
});
