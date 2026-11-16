import { describe, expect, it } from 'vitest';
import { mount } from '@vue/test-utils';
import { createI18n } from 'vue-i18n';
import { QIcon, Quasar } from 'quasar';

import CustomFormViewer from '../CustomFormViewer.vue';
import messages from '@/locales';

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: { en: messages.en },
});

const formDefinition = {
  description: { nl: 'Vul in.', en: 'Fill in.' },
  fieldsets: [
    {
      legend: { nl: 'Stageinformatie', en: 'Internship information' },
      fields: [
        { type: 'text', code: 'voorkennis', label: { nl: 'Voorkennis', en: 'Prior knowledge' } },
        { type: 'text', code: 'treinstation', label: { nl: 'Treinstation', en: 'Train station' } },
        { type: 'textarea', code: 'toelichting', label: { nl: 'Toelichting', en: 'Explanation' } },
        {
          type: 'option_grid',
          code: 'uurroster',
          label: { nl: 'Uurrooster', en: 'Timetable' },
          multiple: true,
          options: [{ value: 'VM', label: { nl: 'VM', en: 'AM' } }],
          rows: [{ value: 'maandag', label: { nl: 'Maandag', en: 'Monday' } }],
        },
      ],
    },
  ],
} as unknown as CustomFormDefinition;

const MarkedDivStub = { props: ['text'], template: '<div data-test="form-description">{{ text }}</div>' };

function mountViewer(formData: CustomFormData) {
  return mount(CustomFormViewer, {
    props: { formDefinition, formData },
    global: { plugins: [Quasar, i18n], stubs: { MarkedDiv: MarkedDivStub } },
  });
}

describe('CustomFormViewer', () => {
  it('shows the data as labels and values', () => {
    const wrapper = mountViewer({ voorkennis: 'iets', treinstation: '', uurroster: ['maandag_VM'] });

    expect(wrapper.text()).toContain('Fill in.');
    expect(wrapper.text()).toContain('Internship information');
    expect(wrapper.text()).toContain('Prior knowledge');
    expect(wrapper.text()).toContain('iets');
    // An empty field stays visible, marked as empty.
    const emptyField = wrapper.findAll('div.q-mb-md').find((node) => node.text().includes('Train station'));
    expect(emptyField?.find('p').text()).toBe('-');
    // Nothing in the view can be edited.
    expect(wrapper.findAll('input, textarea, select, [contenteditable="true"]')).toHaveLength(0);
  });

  it('shows a grid as a table with the selected cells marked', () => {
    const wrapper = mountViewer({ uurroster: ['maandag_VM'] });

    const grid = wrapper.find('[data-test="form-view-grid"]');
    expect(grid.exists()).toBe(true);
    expect(grid.text()).toContain('Monday');
    expect(grid.text()).toContain('AM');
    expect(grid.findComponent(QIcon).exists()).toBe(true);
  });

  it('keeps the line breaks of a textarea', () => {
    const wrapper = mountViewer({ toelichting: 'eerste regel\ntweede regel' });

    const field = wrapper.findAll('div.q-mb-md').find((node) => node.text().includes('Explanation'));
    const text = field?.find('p');
    expect(text?.text()).toBe('eerste regel\ntweede regel');
    // The line breaks survive because the paragraph preserves them in the layout.
    expect(text?.classes()).toContain('form-view__text');
  });
});
