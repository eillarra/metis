import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { QSelect, Quasar } from 'quasar';
import { createMemoryHistory, createRouter } from 'vue-router';

import UmbrellaEditDialog from '../UmbrellaEditDialog.vue';
import MemberPlaceCreateForm from '../MemberPlaceCreateForm.vue';
import { useStore } from '../../../store.js';
import { api } from '@/axios.ts';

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
      place: 'Place | Places',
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
      no_member_places_in_project: 'None of the member places is offered to this project.',
      member_places_filter: 'Show',
      in_project: 'In this project',
      all: 'All',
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

async function setMemberFilter(wrapper: ReturnType<typeof mount>, value: 'project' | 'all') {
  wrapper.findComponent(QSelect).vm.$emit('update:modelValue', value);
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

  it('lists the member places with their location and without the internal code', async () => {
    const { umbrella: seeded } = seedStore();

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);
    await setMemberFilter(wrapper, 'all');

    const row = wrapper.find('tbody tr');
    expect(row.text()).toContain('Member A');
    expect(row.text()).toContain('Ghent');
    expect(wrapper.find('thead').text()).not.toContain('Code');
    expect(wrapper.findAll('h4').map((heading) => heading.text())).toContain('Member places');
  });

  it('falls back to the education place location when the member payload has none', async () => {
    const { store, umbrella: seeded } = seedStore([{ id: 12, name: 'Member A', code: 'A', location: 5 } as PlaceChild]);
    store.education = {
      id: 1,
      rel_places: '/api/v1/educations/1/places/',
      place_locations: [{ id: 5, name: 'Ghent' }],
      place_types: [],
    } as unknown as Education;
    apiGet.mockImplementation((url?: string) => {
      if ((url ?? '').includes('educations/1/places')) {
        return Promise.resolve({ data: [{ id: 12, name: 'Member A', code: 'A', location: 5 }] });
      }
      return Promise.resolve({ data: [] });
    });

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);
    await setMemberFilter(wrapper, 'all');

    expect(wrapper.find('tbody tr').text()).toContain('Ghent');
  });

  it('falls back to the city of the member place address when it has no location', async () => {
    const { store, umbrella: seeded } = seedStore([
      { id: 12, name: 'Member A', code: 'A', location: null } as PlaceChild,
    ]);
    store.education = {
      id: 1,
      rel_places: '/api/v1/educations/1/places/',
      place_locations: [],
      place_types: [],
    } as unknown as Education;
    apiGet.mockImplementation((url?: string) => {
      if ((url ?? '').includes('educations/1/places')) {
        return Promise.resolve({
          data: [
            {
              id: 12,
              name: 'Member A',
              code: 'A',
              location: null,
              addresses: [{ id: 1, address: 'Street 1', postcode: '9000', city: 'Ghent' }],
            },
          ],
        });
      }
      return Promise.resolve({ data: [] });
    });

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);
    await setMemberFilter(wrapper, 'all');

    expect(wrapper.find('tbody tr').text()).toContain('Ghent');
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
    await setMemberFilter(wrapper, 'all');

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

  it('shows only the member places offered to the project by default', async () => {
    const { store, umbrella: seeded } = seedStore([
      { id: 12, name: 'Member A', code: 'A', location: 5, location_name: 'Ghent' },
      { id: 16, name: 'Member B', code: 'B' },
    ]);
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

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);

    expect(wrapper.findAll('tbody tr')).toHaveLength(1);
    expect(wrapper.find('tbody').text()).toContain('Member A');
    expect(wrapper.find('tbody').text()).not.toContain('Member B');

    await setMemberFilter(wrapper, 'all');

    expect(wrapper.findAll('tbody tr')).toHaveLength(2);
    expect(wrapper.find('tbody').text()).toContain('Member B');
  });

  it('tells that no member place is offered to the project when the filter hides them all', async () => {
    const { umbrella: seeded } = seedStore();

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);

    expect(wrapper.findAll('tbody tr')).toHaveLength(0);
    expect(wrapper.text()).toContain('None of the member places is offered to this project.');
  });

  it('follows a member place that was renamed in the store', async () => {
    const { store, umbrella: seeded } = seedStore();
    const member = {
      id: 12,
      name: 'Member A',
      code: 'A',
      location: null,
      children: [],
      tags: [],
      contacts: [],
      addresses: [],
    } as unknown as Place;
    store.educationPlaces.push(member);

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);
    await setMemberFilter(wrapper, 'all');

    expect(wrapper.find('tbody tr').text()).toContain('Member A');

    store.updateObj('place', { ...member, name: 'Renamed member' });
    await flushPromises();

    // The row reads the education place, not the stale children payload of the umbrella.
    expect(wrapper.find('tbody tr').text()).toContain('Renamed member');
  });

  it('saves the umbrella in the store without reloading the places list', async () => {
    const { store, umbrella: seeded } = seedStore();
    vi.mocked(api.put).mockResolvedValue({ data: { ...seeded, name: 'Renamed umbrella' } } as never);
    const getCallsBefore = apiGet.mock.calls.length;

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();

    await wrapper.find('input').setValue('Renamed umbrella');
    await wrapper
      .findAll('button')
      .find((button) => button.text() === 'Save place')!
      .trigger('click');
    await flushPromises();

    expect(api.put).toHaveBeenCalled();
    expect(store.educationPlaces.find((place) => place.id === seeded.id)?.name).toBe('Renamed umbrella');
    // No refetch: the table keeps its rows instead of emptying and showing its loading state.
    expect(apiGet.mock.calls).toHaveLength(getCallsBefore);
  });

  it('shows an empty state when the umbrella has no member places', async () => {
    const { umbrella: seeded } = seedStore([]);

    const wrapper = mount(UmbrellaEditDialog, { props: { obj: makeProjectPlace(seeded) }, global });
    await flushPromises();
    await openMembersTab(wrapper);

    expect(wrapper.text()).toContain('This umbrella place has no member places yet.');
  });
});
