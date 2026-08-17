import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';

import InternshipsTable from '../InternshipsTable.vue';

// Mock the store
vi.mock('../../store.js', () => ({
  useStore: () => ({
    fetchInternships: vi.fn(),
  }),
}));

// Minimal i18n setup
const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      project: 'Project',
      period: 'Period',
      place: 'Place',
      student: 'Student',
      field: { start_date: 'Start', end_date: 'End' },
    },
  },
});

// Minimal Quasar plugin
const global = {
  plugins: [i18n, Quasar],
  stubs: {
    'data-table': {
      template:
        '<div class="data-table-stub"><div v-for="col in columns" :key="col.name">{{ col.label }}</div><div v-for="row in rows" :key="row.id" class="row-stub">{{ row.project_name }}</div></div>',
      props: ['columns', 'rows', 'formComponent', 'sortBy', 'hideToolbar', 'hidePagination'],
    },
  },
};

function mountTable(internships: any[]) {
  return mount(InternshipsTable, {
    props: { internships },
    global,
  });
}

describe('InternshipsTable', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it('shows a project/year column header', async () => {
    const wrapper = mountTable([]);
    await flushPromises();
    const html = wrapper.html();
    expect(html).toContain('Project');
  });

  it('displays the project full_name for each internship', async () => {
    const internships = [
      {
        id: 1,
        start_date: '2025-02-01',
        end_date: '2025-03-01',
        Project: { id: 1, name: 'AJ25-26', full_name: 'Academic Year 25-26' },
        Period: { id: 1, name: 'P1', full_name: 'Period 1' },
        Place: { id: 1, name: 'Hospital A' },
        Student: { id: 1, User: { name: 'Jane Doe' } },
      },
      {
        id: 2,
        start_date: '2026-02-01',
        end_date: '2026-03-01',
        Project: { id: 2, name: 'AJ26-27', full_name: 'Academic Year 26-27' },
        Period: { id: 2, name: 'P2', full_name: 'Period 2' },
        Place: { id: 2, name: 'Hospital B' },
        Student: { id: 2, User: { name: 'John Smith' } },
      },
    ];

    const wrapper = mountTable(internships);
    await flushPromises();

    const html = wrapper.html();
    expect(html).toContain('Academic Year 25-26');
    expect(html).toContain('Academic Year 26-27');
  });

  it('falls back to project name when full_name is not available', async () => {
    const internships = [
      {
        id: 1,
        start_date: '2025-02-01',
        end_date: '2025-03-01',
        Project: { id: 1, name: 'AJ25-26' },
        Period: { id: 1, name: 'P1', full_name: 'Period 1' },
        Place: { id: 1, name: 'Hospital A' },
        Student: { id: 1, User: { name: 'Jane Doe' } },
      },
    ];

    const wrapper = mountTable(internships);
    await flushPromises();

    const html = wrapper.html();
    expect(html).toContain('AJ25-26');
  });

  it('shows dash when no project is available', async () => {
    const internships = [
      {
        id: 1,
        start_date: '2025-02-01',
        end_date: '2025-03-01',
        Project: undefined,
        Period: { id: 1, name: 'P1', full_name: 'Period 1' },
        Place: { id: 1, name: 'Hospital A' },
        Student: { id: 1, User: { name: 'Jane Doe' } },
      },
    ];

    const wrapper = mountTable(internships);
    await flushPromises();

    const html = wrapper.html();
    expect(html).toContain('-');
  });
});
