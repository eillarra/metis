import { describe, it, expect } from 'vitest';
import { mount } from '@vue/test-utils';
import CustomFormFields from '../CustomFormFields.vue';
import { createI18n } from 'vue-i18n';
import audiologyForm from './fixtures/audiology_place_form.json';

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      form: {
        required: 'Required',
      },
    },
  },
} as any);

describe('CustomFormFields.vue', () => {
  const definition = {
    fieldsets: [
      {
        legend: { en: 'Personal Info', nl: 'Persoonlijke Info' },
        fields: [
          {
            code: 'first_name',
            type: 'text',
            label: { en: 'First Name', nl: 'Voornaam' },
            required: true,
          },
          {
            code: 'age',
            type: 'number',
            label: { en: 'Age', nl: 'Leeftijd' },
          },
        ],
      },
    ],
  };

  const mountComponent = (modelValue: any = {}, def: any = definition) => {
    return mount(CustomFormFields, {
      global: {
        plugins: [i18n],
        stubs: {
          MarkedDiv: true,
          QIcon: true,
          QBadge: { template: '<div class="q-badge"><slot /></div>' },
          QInput: {
            template:
              '<input :type="type" :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" class="q-input-stub" />',
            props: ['modelValue', 'label', 'type'],
          },
          QSelect: {
            template:
              '<select :value="modelValue" @change="$emit(\'update:modelValue\', $event.target.value)" class="q-select-stub"></select>',
            props: ['modelValue', 'options'],
          },
          QOptionGroup: {
            template: '<div class="q-option-group-stub"></div>',
            props: ['modelValue', 'options', 'type'],
          },
          DateSelect: {
            template:
              '<input class="date-select-stub" :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" />',
            props: ['modelValue'],
          },
        },
      },
      props: {
        modelValue,
        definition: def,
        lang: 'en',
      },
    });
  };

  it('renders fieldsets and fields', () => {
    const wrapper = mountComponent();

    expect(wrapper.text()).toContain('Personal Info');
    expect(wrapper.text()).toContain('First Name');
    expect(wrapper.text()).toContain('Age');
    expect(wrapper.text()).toContain('Required'); // badge
  });

  it('renders real-world audiology form correctly', () => {
    const wrapper = mountComponent({}, audiologyForm as any);

    // Check specific labels from the JSON
    expect(wrapper.text()).toContain('Internship information');
    expect(wrapper.text()).toContain('Specific prior knowledge required?');
    expect(wrapper.text()).toContain('Patient population');

    // Check that option groups are rendered
    const optionGroups = wrapper.findAll('.q-option-group-stub');
    // Based on json: patientenpopulatie, klinische_activiteiten. (prothetische_activiteiten etc not in fixture)
    // = 2 option groups
    expect(optionGroups.length).toBeGreaterThanOrEqual(2);
  });

  it('emits update:modelValue when text input changes', async () => {
    const wrapper = mountComponent();
    const input = wrapper.find('.q-input-stub');

    await input.setValue('John');

    const emitted = wrapper.emitted('update:modelValue');
    expect(emitted).toBeTruthy();
    const lastEmit = emitted!.slice(-1)[0] as any[];
    // The component emits the ENTIRE model object, not just the field
    // 'age' is initialized to empty string by the component
    expect(lastEmit[0]).toEqual({ first_name: 'John', age: '' });
  });

  it('renders date fields with the date picker and other inputs with their own type', () => {
    const wrapper = mountComponent(
      {},
      {
        fieldsets: [
          {
            fields: [
              { code: 'when', type: 'date', label: { en: 'When', nl: 'Wanneer' } },
              { code: 'mail', type: 'email', label: { en: 'Mail', nl: 'Mail' } },
              { code: 'story', type: 'textarea', label: { en: 'Story', nl: 'Verhaal' } },
            ],
          },
        ],
      },
    );

    expect(wrapper.findAll('.date-select-stub')).toHaveLength(1);
    expect(wrapper.findAll('.q-input-stub').map((input) => input.attributes('type'))).toEqual(['email', 'textarea']);
  });

  it('calculates invalid fields correctly', async () => {
    const wrapper = mountComponent({}); // Empty model

    // Trigger update to force validation
    await wrapper.setProps({ modelValue: { age: '20' } });

    // required field 'first_name' is missing
    const pendingEmits = wrapper.emitted('update:pendingFields');
    expect(pendingEmits).toBeTruthy();
    const lastPending = pendingEmits!.slice(-1)[0] as any[];

    // Expect 'First Name' to be in the list of pending fields
    expect(lastPending[0]).toContain('First Name');

    const validEmits = wrapper.emitted('update:isValid');
    expect(validEmits).toBeTruthy();
    const lastValid = validEmits!.slice(-1)[0] as any[];
    expect(lastValid[0]).toBe(false);
  });

  it('marks form as valid when all required fields are filled', async () => {
    const wrapper = mountComponent({ first_name: 'Jane' });

    // We need to wait for watchers to run immediate or on flush
    await wrapper.vm.$nextTick();

    // Force another update to ensure cycle runs if immediate didn't match
    await wrapper.setProps({ modelValue: { first_name: 'Jane', age: '30' } });

    const validEmits = wrapper.emitted('update:isValid');
    const lastValid = validEmits!.slice(-1)[0] as any[];
    expect(lastValid[0]).toBe(true);
  });
});
