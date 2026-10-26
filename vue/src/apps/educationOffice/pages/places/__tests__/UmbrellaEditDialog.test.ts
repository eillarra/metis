import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';
import { createMemoryHistory, createRouter } from 'vue-router';

import UmbrellaEditDialog from '../UmbrellaEditDialog.vue';
import MemberPlaceCreateForm from '../MemberPlaceCreateForm.vue';
import { useStore } from '../../../store.js';

const apiGet = vi.hoisted(() => vi.fn());

vi.mock('@/axios.ts', () => ({
  api: { put: vi.fn(), post: vi.fn(), get: apiGet, delete: vi.fn() },
}));

vi.mock('@/notify', () => ({
  notify: { success: vi.fn(), apiError: vi.fn(), warning: vi.fn(), info: vi.fn() },
}));

const confirmMock = vi.hoisted(() => vi.fn());
vi.mock('@/dialog', () => ({
  confirm: confirmMock,
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      contact: 'Contact | Contacts',
      member_place: 'Member place | Member places',
      umbrella_place: 'Umbrella place',
      other: 'Other',
      remark: 'Remark | Remarks',
      place_location: 'Location | Locations',
      place_type: 'Place type | Place types',
      member_places_intro: 'Member places are the places grouped under this umbrella place.',
      add_member_places: 'Add member places',
      remove_from_umbrella: 'Remove from umbrella',
      no_member_places: 'This umbrella place has no member places yet.',
      no_member_places_available: 'No places are available to add.',
      admin: 'Admin | Admins',
      field: { name: 'Name', code: 'Code', email: 'Email | Emails' },
      form: {
        new: 'New',
        add: 'Add',
        place: {
          save: 'Save place',
          saved: 'Internship place information saved',
          confirm_remove_member: 'Are you sure you want to remove {name} from this umbrella place?',
          create: { umbrella_intro: 'An umbrella place groups other places.' },
        },
      },
    },
  },
});

const router = createRouter({
  history: createMemoryHistory(),
  routes: [{ path: '/', component: { template: '<div />' } }],
});

const FullDialogStub = {
  props: ['icon', 'title'],
  template: '<div><slot name="menu" /><slot name="page" /><slot name="footer" /></div>',
};

const DialogFooterStub = {
  template: '<div><slot name="left" /><slot /></div>',
};

const FormBtnStub = {
  props: ['label'],
  emits: ['click'],
  template: '<button @click="$emit(\'click\')">{{ label }}</button>',
};

const global = {
  plugins: [i18n, Quasar, router],
  stubs: {
    FullDialog: FullDialogStub,
    DialogFooter: DialogFooterStub,
    FormBtn: FormBtnStub,
    PlaceContacts: true,
    EmailsView: true,
    RemarksView: true,
  },
};

const umbrella = {
  id: 10,
  self: '/api/v1/educations/1/places/10/',
  name: 'Umbrella',
  code: 'UMB',
  is_umbrella: true,
  parent: null,
  children: [{ id: 12, name: 'Member A', code: 'A', location: 5, location_name: 'Ghent' }],
  contacts: [],
  tags: [],
} as unknown as Place;

function makeProjectPlace(place: Place): ProjectPlace {
  return {
    place,
    id: null,
    self: '',
    project: null,
    disciplines: [],
    Disciplines: [],
    availability_set: [],
    _periods: new Set<number>(),
  } as unknown as ProjectPlace;
}

function seedStore(children = umbrella.children) {
  const store = useStore();
  const seededUmbrella = { ...umbrella, children } as Place;
  store.educationPlaces = [
    seededUmbrella,
    {
      id: 11,
      name: 'Free place',
      code: 'F',
      is_umbrella: false,
      parent: null,
      children: [],
      tags: [],
    } as unknown as Place,
    {
      id: 13,
      name: 'Other umbrella',
      code: 'O',
      is_umbrella: true,
      parent: null,
      children: [],
      tags: [],
    } as unknown as Place,
  ];
  return { store, umbrella: seededUmbrella };
}

async function openMembersTab(wrapper: ReturnType<typeof mount>) {
  const menuItem = wrapper.find('[data-test="members-tab"]');
  expect(menuItem.exists()).toBe(true);
  await menuItem.trigger('click');
  await flushPromises();
}

describe('UmbrellaEditDialog', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    confirmMock.mockImplementation((_message: string, callback: () => void) => callback());
  });

  it('labels the main block as an umbrella place', async () => {
    const { umbrella: seeded } = seedStore();

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();

    expect(wrapper.text()).toContain('Umbrella place');
  });

  it('lists the member places in the places table with their code and location', async () => {
    const { umbrella: seeded } = seedStore();

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);

    const row = wrapper.find('tbody tr');
    expect(row.text()).toContain('Member A');
    expect(row.text()).toContain('A');
    expect(row.text()).toContain('Ghent');
    expect(wrapper.findAll('h4').map((heading) => heading.text())).toContain('Member places');
  });

  it('opens the member place create form through the same new button as the other tables', async () => {
    const { umbrella: seeded } = seedStore();

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);

    await wrapper
      .findAll('button')
      .find((button) => button.text() === 'New')!
      .trigger('click');
    await flushPromises();

    expect(wrapper.findComponent(MemberPlaceCreateForm).exists()).toBe(true);
  });

  it('removes a member place immediately after confirmation through the store', async () => {
    const { store, umbrella: seeded } = seedStore();
    const setUmbrellaMembers = vi
      .spyOn(store, 'setUmbrellaMembers')
      .mockResolvedValue({ ...seeded, children: [] } as unknown as Place);

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);

    const cells = wrapper.findAll('tbody tr')[0].findAll('td');
    await cells[cells.length - 1].find('.q-icon').trigger('click');
    await flushPromises();

    expect(setUmbrellaMembers).toHaveBeenCalledWith(seeded, { add: [], remove: [12] });
  });

  it('opens the edit dialog of a member place that is offered to the project', async () => {
    const { store, umbrella: seeded } = seedStore();
    store.projects = [{ id: 1, rel_places: '/api/v1/projects/1/places/', periods: [] } as unknown as Project];
    store.selectedProjectId = 1;
    apiGet.mockImplementation((url?: string) => {
      if ((url ?? '').includes('projects/1/places')) {
        return Promise.resolve({
          data: [
            {
              id: 100,
              project: 1,
              place: { id: 12, name: 'Member A', parent: 10, tags: [] },
              disciplines: [],
              availability_set: [],
            },
          ],
        });
      }
      return Promise.resolve({ data: [] });
    });
    await flushPromises();
    expect(store.projectPlaces).toHaveLength(1);

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);

    const edit = wrapper.find('[data-test="edit-member"]');
    expect(edit.exists()).toBe(true);
    await edit.trigger('click');

    expect(wrapper.emitted('edit:row')).toEqual([[{ _self: store.projectPlaces[0] }]]);
  });

  it('shows an empty state when the umbrella has no member places', async () => {
    const { umbrella: seeded } = seedStore([]);

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);

    expect(wrapper.text()).toContain('This umbrella place has no member places yet.');
  });
});
