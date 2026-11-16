import { beforeEach, describe, expect, it } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar, QIcon } from 'quasar';

import InternshipDialog from '../InternshipDialog.vue';
import { useStore } from '../../../store.js';
import messages from '@/locales';
import { iconInfoSheet } from '@/icons';

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: { en: messages.en },
});

const InfoSheetViewStub = {
  props: ['data', 'form', 'subject', 'audience'],
  template: '<div data-test="info-sheet-view" />',
};

const global = {
  plugins: [Quasar, i18n],
  stubs: {
    FullDialog: { template: '<div><slot name="menu" /><slot name="page" /></div>' },
    DateSelect: true,
    ReadonlyField: true,
    FilesView: true,
    EvaluationsForm: true,
    EvaluationsView: true,
    MentorsView: true,
    PlaceBox: true,
    TimesheetsView: true,
    TimesheetsForm: true,
    FormBtn: true,
    InfoSheetView: InfoSheetViewStub,
  },
};

function makeEducation(placeForm: CustomFormDefinition | null): EducationTiny {
  return {
    id: 1,
    code: 'edu',
    short_name: 'EDU',
    configuration: {
      student_can_update_dates: false,
      timesheets: [],
      places: { form: placeForm },
    },
  } as unknown as EducationTiny;
}

function makePlace(): Place {
  return {
    id: 10,
    name: 'Place C',
    info_sheet: { voorkennis: 'iets' },
  } as unknown as Place;
}

function makeInternship(place: Place | undefined): Internship {
  return {
    id: 1,
    uuid: 'internship-uuid',
    student: 1,
    discipline: 1,
    is_approved: false,
    start_date: '2026-01-01',
    end_date: '2026-02-01',
    rel_files: '/api/v1/rel/1/files/',
    Student: { User: { name: 'Student Name' } },
    Discipline: { name: 'Nursing' },
    Place: place,
  } as unknown as Internship;
}

function seedStore(placeForm: CustomFormDefinition | null) {
  const store = useStore();
  store.education = makeEducation(placeForm);
  store.project = { id: 3, periods: [], configuration: { places: { file_types: [] } } } as unknown as Project;
  store.projects = [store.project];
}

function mountDialog(obj: Internship) {
  return mount(InternshipDialog, { props: { obj }, global });
}

describe('studentArea InternshipDialog', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it('opens the place info sheet from the internship section', async () => {
    const form = { fieldsets: [] } as unknown as CustomFormDefinition;
    seedStore(form);

    const wrapper = mountDialog(makeInternship(makePlace()));
    await flushPromises();

    const labels = wrapper.findAll('.q-item').map((node) => node.text());
    const infoSheet = wrapper.findAll('.q-item').find((node) => node.text() === 'Info sheet of the place');
    expect(infoSheet).toBeDefined();
    expect(infoSheet!.findComponent(QIcon).props('name')).toBe(iconInfoSheet);
    expect(labels.indexOf('Info sheet of the place')).toBe(labels.indexOf('Documents') + 1);

    await infoSheet!.trigger('click');
    await flushPromises();

    const view = wrapper.findComponent(InfoSheetViewStub);
    expect(view.exists()).toBe(true);
    expect(view.props('data')).toEqual({ voorkennis: 'iets' });
    expect(view.props('form')).toEqual(form);
    expect(view.props('subject')).toBe('place');
    expect(view.props('audience')).toBe('student');
  });

  it('offers no place info sheet when the education defines no place form', async () => {
    seedStore(null);

    const wrapper = mountDialog(makeInternship(makePlace()));
    await flushPromises();

    expect(wrapper.findAll('.q-item').find((node) => node.text() === 'Info sheet of the place')).toBeUndefined();
    expect(wrapper.find('[data-test="info-sheet-view"]').exists()).toBe(false);
  });

  it('offers no place info sheet when the internship has no place', async () => {
    seedStore({ fieldsets: [] } as unknown as CustomFormDefinition);

    const wrapper = mountDialog(makeInternship(undefined));
    await flushPromises();

    expect(wrapper.findAll('.q-item').find((node) => node.text() === 'Info sheet of the place')).toBeUndefined();
    expect(wrapper.find('[data-test="info-sheet-view"]').exists()).toBe(false);
  });
});
