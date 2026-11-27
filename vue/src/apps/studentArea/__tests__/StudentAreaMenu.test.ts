import { beforeEach, describe, expect, it } from 'vitest';
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';

import StudentAreaMenu from '../StudentAreaMenu.vue';
import { useStore } from '../store';

const QItemStub = {
  props: ['disable'],
  template: '<div class="q-item-stub" :data-disabled="String(!!disable)"><slot /></div>',
};

function mountMenu() {
  return mount(StudentAreaMenu, {
    global: {
      mocks: { $t: (key: string) => key, $q: { screen: { gt: { sm: true } } } },
      stubs: {
        'q-scroll-area': { template: '<div><slot /></div>' },
        'q-list': { template: '<div><slot /></div>' },
        'q-item': QItemStub,
        'q-item-label': { template: '<div><slot /></div>' },
        'q-item-section': { template: '<div><slot /></div>' },
        'q-icon': true,
      },
    },
  });
}

function seedStore({ withText = false, signatures }: { withText?: boolean; signatures?: Signature[] } = {}) {
  const store = useStore();
  const project = { id: 7, name: 'Project', full_name: 'Education / Project' } as Project;
  const education = {
    id: 1,
    code: 'test',
    short_name: 'test',
    office_email: 'office@example.com',
    configuration: {
      project_text_types: withText
        ? [{ code: 'agreement', title: { en: 'Agreement', nl: 'Akkoord' }, signature_required: true }]
        : [],
      students: { form: null },
      has_certificate: false,
    },
  } as unknown as EducationTiny;
  const texts = withText
    ? ([{ id: 10, code: 'agreement', title_en: 'Agreement', title_nl: 'Akkoord' }] as unknown as TextEntry[])
    : [];

  store.setData(education, [project], [], project, texts, [], [], []);

  if (signatures !== undefined) {
    store.signatures = signatures;
  }

  return store;
}

function itemDisabled(wrapper: ReturnType<typeof mountMenu>, index: number): boolean {
  return wrapper.findAll('.q-item-stub')[index].attributes('data-disabled') === 'true';
}

describe('studentArea StudentAreaMenu', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it('keeps the internship pages reachable while the signature state is unknown', () => {
    seedStore();

    const wrapper = mountMenu();

    expect(itemDisabled(wrapper, 1)).toBe(false); // planning
    expect(itemDisabled(wrapper, 2)).toBe(false); // documents
  });

  it('keeps the internship pages disabled while loading', () => {
    const store = seedStore();
    store.initializing = true;

    const wrapper = mountMenu();

    expect(itemDisabled(wrapper, 1)).toBe(true);
    expect(itemDisabled(wrapper, 2)).toBe(true);
  });

  it('disables the internship pages when required texts are unsigned', () => {
    seedStore({ withText: true, signatures: [] });

    const wrapper = mountMenu();

    expect(itemDisabled(wrapper, 1)).toBe(true);
    expect(itemDisabled(wrapper, 2)).toBe(true);
  });

  it('enables the internship pages when all required texts are signed', () => {
    seedStore({ withText: true, signatures: [{ object_id: 10 } as unknown as Signature] });

    const wrapper = mountMenu();

    expect(itemDisabled(wrapper, 1)).toBe(false);
    expect(itemDisabled(wrapper, 2)).toBe(false);
  });
});
