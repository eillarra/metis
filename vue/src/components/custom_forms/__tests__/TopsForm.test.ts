import { describe, it, expect, vi } from 'vitest';
import { mount } from '@vue/test-utils';
import { createI18n } from 'vue-i18n';
import TopsForm from '../TopsForm.vue';

// i18n Mock
const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      'questionings.constraints.tops_locations': 'Location Constraints',
      'questionings.constraints.max_choices': 'Max {count}',
      'form.save': 'Save',
      'form.update': 'Update',
    },
  },
} as any);

// Mock child components
const QSelect = {
  template:
    '<select :value="modelValue" @change="update" class="q-select-stub"><option v-for="opt in options" :key="opt.value" :value="opt">{{ opt.label }}</option></select>',
  props: ['modelValue', 'options', 'label'],
  methods: {
    update(event: Event) {
      const select = event.target as HTMLSelectElement;
      // @ts-expect-error -- stub options are loosely typed
      this.$emit('update:modelValue', this.options[select.selectedIndex]);
    },
  },
};

const QOptionGroup = {
  template: `
    <div class="q-option-group-stub">
      <div v-for="opt in options" :key="opt.label" @click="$emit('update:modelValue', opt.value)">
        {{ opt.label }}
      </div>
    </div>
  `,
  props: ['modelValue', 'options'],
};

const MarkedDivStub = {
  template: '<div class="marked-div-stub">{{ text }}</div>',
  props: ['text'],
};

// Mock the composable useFormDefinition
// Ideally we mock the module, but since it's imported in script setup
// we can also rely on passing props that satisfy the internal requirements
// or mock the module. Since useTopsOptions is also there, let's mock modules.

vi.mock('@/composables/questionings', () => ({
  useFormDefinition: (def: any) => ({
    formTitle: 'Test Form',
    formDescription: { value: 'See [[PDF]({{ questioning.get_places_pdf }})]' },
    triageQuestion: def.value.triage_question ? 'Triage?' : undefined,
  }),
  useTopsOptions: (_places: any, _tops: any) => ({
    options: {
      value: [
        { value: 1, label: 'Place A' },
        { value: 2, label: 'Place B' },
      ],
    },
    locationsMap: {},
    locationsConstraints: [],
  }),
}));

// Axios Mock
vi.mock('@/axios', () => ({
  api: {
    put: vi.fn(),
    post: vi.fn(),
  },
}));

vi.mock('@/notify', () => ({
  notify: { success: vi.fn() },
}));

describe('TopsForm.vue', () => {
  const definition = {
    num_tops: 2,
    triage_question: { en: 'Skip?' },
    require_motivation: false,
  };

  const questioning = {
    id: 1,
    form_definition: definition,
    places_pdf: '/nl/stages/audio/files/p/42/project_place_information.pdf',
  };

  const mountComponent = (modelValue: any[] = []) => {
    return mount(TopsForm, {
      global: {
        plugins: [i18n],
        stubs: {
          MarkedDiv: MarkedDivStub,
          DialogForm: { template: '<div><slot name="page" /><slot name="footer" /></div>' },
          FormBtn: {
            template: '<button @click="$emit(\'click\')" :disabled="disable">Save</button>',
            props: ['disable', 'label'],
          },
          QSelect,
          QOptionGroup,
          QSeparator: true,
          QInput: true,
          DialogFooter: { template: '<div><slot /><slot name="left" /></div>' },
          QChip: true,
        },
      },
      props: {
        apiEndpoint: '/api/',
        questioning: questioning as any,
        modelValue,
        projectPlaces: [],
        skipPlaceIds: [],
        skipDisciplineIds: [],
      },
    });
  };

  it('renders triage question if present', () => {
    const wrapper = mountComponent();
    expect(wrapper.text()).toContain('Triage?');
    expect(wrapper.find('.q-option-group-stub').exists()).toBe(true);
  });

  it('resolves the places PDF token before rendering the description', () => {
    const wrapper = mountComponent();
    const description = wrapper.find('.marked-div-stub');

    expect(description.text()).toContain('/nl/stages/audio/files/p/42/project_place_information.pdf');
    expect(description.text()).not.toContain('{{ questioning.get_places_pdf }}');
  });

  it('renders select boxes equal to num_tops when triage is false', async () => {
    const wrapper = mountComponent();

    // Select "Nee" (false) on triage
    await wrapper.find('.q-option-group-stub div:nth-child(2)').trigger('click');

    expect(wrapper.findAll('.q-select-stub')).toHaveLength(2); // num_tops = 2
  });

  it('disables save button when form is invalid', async () => {
    const wrapper = mountComponent();

    // Triage is null initially, so form should be invalid?
    // In code: if (mutableTriage.value === true) return true;
    // selectedTops.length === num_tops.

    await wrapper.find('.q-option-group-stub div:nth-child(2)').trigger('click'); // False (show form)

    const btn = wrapper.find('button');
    expect(btn.attributes('disabled')).toBeDefined(); // Should be disabled as no tops selected
  });

  it('enables save button when triage is true (skip)', async () => {
    const wrapper = mountComponent();

    // Select "Ja" (true) on triage
    await wrapper.find('.q-option-group-stub div:nth-child(1)').trigger('click');

    const btn = wrapper.find('button');
    expect(btn.attributes('disabled')).toBeUndefined();
  });

  it('filters options when searching', async () => {
    const wrapper = mountComponent();
    await wrapper.find('.q-option-group-stub div:nth-child(2)').trigger('click'); // Show form

    const select = wrapper.findComponent(QSelect);
    // Props options should initially have 2 items
    expect(select.props('options')).toHaveLength(2);

    // Trigger filter event
    // Quasar filter signature: (inputValue, updateCallback, abortCallback)
    select.vm.$emit('filter', 'Place A', (fn: any) => fn());
    await wrapper.vm.$nextTick();

    // Props options should now be filtered
    expect(select.props('options')).toHaveLength(1);
    expect(select.props('options')[0].label).toBe('Place A');

    // Trigger filter empty to reset
    select.vm.$emit('filter', '', (fn: any) => fn());
    await wrapper.vm.$nextTick();
    expect(select.props('options')).toHaveLength(2);
  });
});
