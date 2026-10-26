import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar, QCheckbox, QInput } from 'quasar';

import ContactCreateForm from '../ContactCreateForm.vue';

const apiGet = vi.hoisted(() => vi.fn());
const apiPost = vi.hoisted(() => vi.fn());

vi.mock('@/axios', () => ({
  api: {
    get: apiGet,
    post: apiPost,
  },
}));

vi.mock('@/notify', () => ({
  notify: { success: vi.fn(), warning: vi.fn(), apiError: vi.fn() },
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      contact: 'Contact | Contacts',
      place: 'Place | Places',
      mentor: 'Mentor | Mentors',
      admin: 'Admin | Admins',
      field: { name: 'Name', email: 'Email' },
      form: {
        back: 'Back',
        skip: 'Skip',
        create: 'Create',
        add_to_place: 'Add to place',
        contact: {
          create: {
            add_existing: 'Add an existing user',
            search: 'Search a user',
            new: 'Create a new user',
            create_and_welcome: 'Create the account and send a welcome email.',
            create_no_welcome: 'Create the account.',
            success: 'Contact created',
            exists_warning: 'This user already exists',
          },
        },
      },
    },
  },
});

const global = {
  plugins: [i18n, Quasar],
  stubs: { DialogForm: { template: '<div><slot name="page" /><slot name="footer" /></div>' } },
};

function makePlace(overrides: Partial<Place> = {}): Place {
  return {
    id: 10,
    name: 'Umbrella',
    code: 'UMB',
    self: '/api/v1/educations/1/places/10/',
    rel_contacts: '/api/v1/educations/1/places/10/contacts/',
    is_umbrella: true,
    parent: null,
    children: [],
    contacts: [],
    tags: [],
    ...overrides,
  } as unknown as Place;
}

function inputWithLabel(wrapper: ReturnType<typeof mount>, label: string) {
  return wrapper.findAllComponents(QInput).find((input) => input.props('label') === label);
}

describe('ContactCreateForm', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    apiGet.mockResolvedValue({ data: { results: [] } });
    apiPost.mockResolvedValue({ data: { id: 1, place: 10 } });
  });

  it('offers no admin or mentor selector for an umbrella place', async () => {
    const wrapper = mount(ContactCreateForm, { props: { parent: makePlace(), adminOnly: true }, global });
    await flushPromises();

    expect(wrapper.findAllComponents(QCheckbox)).toHaveLength(0);
  });

  it('invites a colleague as an admin without a mentor right for an umbrella place', async () => {
    const wrapper = mount(ContactCreateForm, { props: { parent: makePlace(), adminOnly: true }, global });
    await flushPromises();

    await wrapper
      .findAll('button')
      .find((button) => button.text() === 'Skip')!
      .trigger('click');
    await flushPromises();

    inputWithLabel(wrapper, 'Name')!.vm.$emit('update:modelValue', 'Jane Doe');
    inputWithLabel(wrapper, 'Email')!.vm.$emit('update:modelValue', 'jane.doe@example.com');
    await flushPromises();

    await wrapper
      .findAll('button')
      .find((button) => button.text() === 'Create')!
      .trigger('click');
    await flushPromises();

    expect(apiPost).toHaveBeenCalledWith('/api/v1/educations/1/places/10/invite/', {
      name: 'Jane Doe',
      emails: ['jane.doe@example.com'],
      project_id: null,
      data: { is_admin: true, is_mentor: false },
    });
  });

  it('keeps the selector and the chosen flags for a regular place', async () => {
    const wrapper = mount(ContactCreateForm, {
      props: { parent: makePlace({ id: 20, is_umbrella: false }) },
      global,
    });
    await flushPromises();

    expect(wrapper.findAllComponents(QCheckbox)).toHaveLength(2);
  });
});
