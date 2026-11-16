import { describe, expect, it } from 'vitest';
import { mount } from '@vue/test-utils';
import { createI18n } from 'vue-i18n';

import InfoSheetView from '../InfoSheetView.vue';
import messages from '@/locales';

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: { en: messages.en },
});

const CustomFormViewerStub = {
  props: { formDefinition: Object, formData: Object },
  template: '<div data-test="form-viewer" />',
};

const NoResultsStub = { template: '<div data-test="no-results" />' };

const form = { fieldsets: [] } as unknown as CustomFormDefinition;

function mountView(props: {
  data: CustomFormData;
  form: CustomFormDefinition | null;
  subject?: 'place' | 'student';
  audience?: 'office' | 'student';
}) {
  return mount(InfoSheetView, {
    props,
    global: {
      plugins: [i18n],
      stubs: { CustomFormViewer: CustomFormViewerStub, NoResults: NoResultsStub },
    },
  });
}

describe('InfoSheetView', () => {
  it('shows the info sheet as read-only', () => {
    const wrapper = mountView({ data: { voorkennis: 'iets' }, form });

    const viewer = wrapper.findComponent(CustomFormViewerStub);
    expect(viewer.props('formDefinition')).toEqual(form);
    expect(viewer.props('formData')).toEqual({ voorkennis: 'iets' });
    expect(wrapper.text()).toContain('filled in by the place itself');
    expect(wrapper.find('[data-test="no-results"]').exists()).toBe(false);
  });

  it('names the student as the owner of a student sheet', () => {
    const wrapper = mountView({ data: {}, form, subject: 'student' });

    expect(wrapper.text()).toContain('filled in by the student themselves');
  });

  it('tells a student that the place fills in the place sheet', () => {
    const wrapper = mountView({ data: {}, form, subject: 'place', audience: 'student' });

    expect(wrapper.text()).toContain('filled in by your internship place');
  });

  it('shows that there is no sheet when the education defines no form', () => {
    const wrapper = mountView({ data: {}, form: null });

    expect(wrapper.find('[data-test="form-viewer"]').exists()).toBe(false);
    expect(wrapper.find('[data-test="no-results"]').exists()).toBe(true);
  });
});
