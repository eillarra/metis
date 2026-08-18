import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import { createI18n } from 'vue-i18n';

import EvaluationsView from '../EvaluationsView.vue';

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      evaluation: 'Evaluations',
      evaluation_final: 'Final',
      remark: 'Remark',
      yes: 'Yes',
      no: 'No',
    },
  },
} as any);

const mockApi = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock('@/axios.ts', () => ({ api: mockApi }));

const MarkedDivStub = { template: '<div class="marked-div-stub">{{ text }}</div>', props: ['text'] };
const TableRowRemarkStub = { template: '<span class="table-row-remark-stub">{{ remark }}</span>', props: ['remark'] };

const formDefinition: EvaluationFormDefinition = {
  title: null,
  description: null,
  intermediate_evaluations: 0,
  with_global_remarks: false,
  scores: [
    { value: '1', label: { en: 'Poor', nl: 'Slecht' }, points: 1, only_for_global_score: false },
    { value: '2', label: { en: 'Good', nl: 'Goed' }, points: 2, only_for_global_score: false },
  ],
  sections: [
    {
      code: 'sec1',
      title: { en: 'Section 1', nl: 'Sectie 1' },
      description: null,
      cross_items: [],
      with_score: false,
      with_remarks: true,
      items: [
        {
          value: 'item_score',
          label: { en: 'Score item', nl: 'Score item' },
          description: null,
          score_type: 'score',
          score_help_texts: [],
          score_config: {},
        },
        {
          value: 'item_yesno',
          label: { en: 'Yes/no item', nl: 'Ja/nee item' },
          description: { en: 'Some help text', nl: 'Wat hulptekst' },
          score_type: 'yes_no',
          score_help_texts: [],
          score_config: {},
        },
        {
          value: 'item_points',
          label: { en: 'Points item', nl: 'Punten item' },
          description: null,
          score_type: 'points',
          score_help_texts: [],
          score_config: { max: 10, min: 0, step: 1 },
        },
      ],
    },
  ],
};

const evaluation = {
  id: 1,
  self: '/api/evaluations/1',
  uuid: 'u1',
  intermediate: 0,
  name: 'Evaluation 1',
  url: '/api/evaluations/1.pdf',
  form: 1,
  is_approved: true,
  is_self_evaluation: false,
  form_definition: formDefinition,
  data: {
    global_score: null,
    sections: {
      sec1: {
        score: null,
        scores: {
          item_score: ['1', null, null, null],
          item_yesno: ['yes', null, 'Nice job', null],
          item_points: [7, null, null, null],
        },
        remarks: 'General remark for section',
      },
    },
  },
};

describe('EvaluationsView.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  const mountComponent = () => {
    return mount(EvaluationsView, {
      global: {
        plugins: [i18n],
        stubs: {
          MarkedDiv: MarkedDivStub,
          TableRowRemark: TableRowRemarkStub,
          QTabs: true,
          QTab: true,
          QTabPanels: { template: '<div><slot /></div>' },
          QTabPanel: { template: '<div><slot /></div>' },
          QMarkupTable: { template: '<table><slot /></table>' },
          QBadge: true,
          QCard: true,
          QIcon: true,
          QTooltip: true,
          QToggle: true,
          QBtn: true,
        },
      },
      props: {
        internship: {
          rel_evaluations: '/api/internships/1/evaluations',
          evaluation_periods: [],
        } as unknown as Internship,
      },
    });
  };

  it('shows the item description', async () => {
    mockApi.get.mockResolvedValue({ data: [evaluation] });
    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.text()).toContain('Some help text');
  });

  it('renders a score-type item with its score label', async () => {
    mockApi.get.mockResolvedValue({ data: [evaluation] });
    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.text()).toContain('Poor');
  });

  it('renders a yes_no-type item as Yes/No', async () => {
    mockApi.get.mockResolvedValue({ data: [evaluation] });
    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.text()).toContain('Yes');
  });

  it('renders a points-type item as the raw value', async () => {
    mockApi.get.mockResolvedValue({ data: [evaluation] });
    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.text()).toContain('7');
  });

  it('shows a per-score remark via TableRowRemark', async () => {
    mockApi.get.mockResolvedValue({ data: [evaluation] });
    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.text()).toContain('Nice job');
  });

  it('shows the section remarks row even when with_score is false', async () => {
    mockApi.get.mockResolvedValue({ data: [evaluation] });
    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.text()).toContain('General remark for section');
    expect(wrapper.text()).not.toContain('Deelscore');
  });
});
