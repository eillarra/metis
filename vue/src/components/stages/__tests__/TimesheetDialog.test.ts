import { describe, expect, it, vi } from 'vitest';
import { mount } from '@vue/test-utils';
import { createI18n } from 'vue-i18n';
import { Quasar } from 'quasar';

import TimesheetDialog from '../TimesheetDialog.vue';
import messages from '@/locales';

vi.mock('@inertiajs/vue3', () => ({
  usePage: () => ({
    props: {
      education: {
        configuration: {
          timesheets: [
            {
              code: 'default',
              title: { nl: 'Standaard', en: 'Default' },
              template: null,
              visible: [],
              discipline_id: null,
              form: {
                fieldsets: [
                  {
                    legend: { nl: 'Werkzaamheden', en: 'Activities' },
                    fields: [
                      { type: 'textarea', code: 'taken', label: { nl: 'Taken', en: 'Tasks' } },
                      {
                        type: 'option_group',
                        code: 'sfeer',
                        label: { nl: 'Sfeer', en: 'Atmosphere' },
                        multiple: true,
                        options: [{ value: 'fijn', label: { nl: 'Fijn', en: 'Pleasant' } }],
                      },
                      { type: 'text', code: 'opmerkingen', label: { nl: 'Opmerkingen', en: 'Remarks' } },
                    ],
                  },
                ],
              },
            },
          ],
        },
      },
    },
  }),
}));

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages,
});

const FullDialogStub = { template: '<div><slot name="page" /></div>' };

function mountDialog() {
  return mount(TimesheetDialog, {
    props: {
      obj: {
        id: 1,
        date: '2026-10-01',
        start_time_am: '09:00:00',
        end_time_am: '12:00:00',
        start_time_pm: '13:00:00',
        end_time_pm: '17:00:00',
        duration: '07:00:00',
        is_approved: true,
        data: { taken: 'Cliënten begeleid', sfeer: ['fijn'] },
      } as unknown as Timesheet,
    },
    global: {
      plugins: [Quasar, i18n],
      stubs: { FullDialog: FullDialogStub },
    },
  });
}

describe('TimesheetDialog', () => {
  it('shows the submitted timesheet form as labels and values', () => {
    const wrapper = mountDialog();

    expect(wrapper.text()).toContain('Activities');
    expect(wrapper.text()).toContain('Tasks');
    expect(wrapper.text()).toContain('Cliënten begeleid');
    expect(wrapper.text()).toContain('Pleasant');
    // A field the student left open stays visible, marked as empty.
    expect(wrapper.findAll('p').map((node) => node.text())).toContain('-');
  });
});
