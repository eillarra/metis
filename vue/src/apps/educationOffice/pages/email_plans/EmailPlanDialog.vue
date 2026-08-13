<style scoped></style>

<template>
  <full-dialog :icon="iconEmailPlan" :title="$t('email_plan')" class="large">
    <template #menu>
      <q-list :dense="$q.screen.gt.sm" class="q-mt-xs">
        <q-item-label header>{{ $t('configuration') }}</q-item-label>
        <q-item clickable @click="tab = 'content'" :active="tab === 'content'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconEdit" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('email_template') }}</q-item-section>
        </q-item>

        <q-item clickable @click="tab = 'recipients'" :active="tab === 'recipients'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconContacts" size="xs" />
          </q-item-section>
          <q-item-section>{{ $t('target_group') }}</q-item-section>
        </q-item>

        <template v-if="isEdit">
          <q-item-label header>Logs</q-item-label>
          <q-item clickable @click="tab = 'emails'" :active="tab == 'emails'" active-class="bg-ugent text-white">
            <q-item-section avatar>
              <q-icon :name="iconEmails" size="xs"></q-icon>
            </q-item-section>
            <q-item-section>{{ $t('field.email', 9) }}</q-item-section>
          </q-item>
        </template>
      </q-list>
    </template>

    <template #page>
      <q-form ref="formRef" class="full-height column">
        <q-tab-panels v-model="tab" class="q-pb-lg">
          <!-- Content Tab -->
          <q-tab-panel name="content">
            <div class="row q-col-gutter-sm q-mb-lg">
              <h4 class="col-12 col-md-3 q-mt-none q-mb-none">{{ $t('email_template') }}</h4>
            </div>
            <div class="row q-col-gutter-y-sm q-col-gutter-x-lg">
              <date-select v-model="form.send_at" :label="$t('field.start')" type="datetime" class="col-12 col-md-6">
                <template #hint>
                  <p class="text-caption q-mb-none">{{ $t('form.email_plan.send_time_auto_adjust_note') }}</p>
                </template>
              </date-select>
              <readonly-field :label="$t('field.status')" :value="statusLabel" class="col-12 col-md-6" />
            </div>
            <q-input v-model="form.subject" dense :label="$t('field.subject')" class="q-mt-sm q-mb-md" />
            <email-template-cheat-sheet :project="project" :context-schema="planContextSchema" class="q-mb-md" />
            <markdown-toast-editor v-model="form.content" />
          </q-tab-panel>

          <!-- Recipients Tab -->
          <q-tab-panel name="recipients" class="column full-height">
            <div class="row q-col-gutter-xl">
              <!-- Sidebar Filters -->
              <div class="col-12 col-md-3 column">
                <h4 class="q-mt-none q-mb-lg">
                  {{ $t('target_group') }}
                </h4>
                <q-select
                  v-model="form.recipient_filters.target_type"
                  :options="targetTypeOptions"
                  :label="$t('form.email_plan.target_type')"
                  dense
                  options-dense
                  emit-value
                  map-options
                  class="full-width"
                />

                <div v-if="showContactFilters" class="q-mt-md">
                  <!-- Contact Types Radio -->
                  <div class="text-caption q-mb-xs">{{ $t('type') }}</div>
                  <q-option-group v-model="contactTypeSelection" :options="contactTypeOptions" dense color="primary" />
                </div>

                <!-- Block Filter (Students) -->
                <div v-if="showBlockFilter" class="q-mt-md">
                  <div class="text-caption q-mb-xs">{{ $t('program_block', 9) }}</div>
                  <q-option-group
                    v-model="form.recipient_filters.block_ids"
                    :options="blockOptions"
                    type="checkbox"
                    dense
                    color="primary"
                  />
                </div>

                <!-- Period Filter (Shared) -->
                <div v-if="showPeriodFilter" class="q-mt-md">
                  <div class="text-caption q-mb-xs">{{ $t('period', 9) }}</div>
                  <q-option-group
                    v-model="form.recipient_filters.period_ids"
                    :options="periodOptions"
                    type="checkbox"
                    dense
                    color="primary"
                  />
                </div>

                <!-- Discipline Filter (Only Students with Internship) -->
                <div v-if="showDisciplineFilter" class="q-mt-md">
                  <div class="text-caption q-mb-xs">{{ $t('discipline', 9) }}</div>
                  <q-option-group
                    v-model="form.recipient_filters.discipline_ids"
                    :options="disciplineOptions"
                    type="checkbox"
                    dense
                    color="primary"
                  />
                </div>

                <div v-if="form.recipient_filters.target_type === 'students_with_internship'" class="q-mt-md">
                  <q-toggle
                    v-model="form.recipient_filters.missing_self_evaluation"
                    :label="$t('only_missing_self_evaluation')"
                    left-label
                  />
                </div>
              </div>

              <!-- Recipients Table -->
              <div class="col-12 col-md-9 column">
                <h4 class="q-mt-none">
                  {{ $t('recipient', 9) }}
                  <span v-if="recipientPreview">({{ recipientPreview?.recipient_count || 0 }})</span>
                </h4>
                <data-table
                  :loading="previewRecipientsLoading"
                  :columns="recipientColumns"
                  :rows="recipientRows"
                  :query-columns="['name', 'email']"
                  sort-by="name"
                  :rows-per-page="10"
                  in-dialog
                  hide-column-selector
                  row-clickable
                  @row-click="(row: any) => previewEmail(row.id)"
                >
                  <template #actions="{ row }">
                    <q-icon
                      :name="iconEye"
                      color="dark"
                      size="xs"
                      class="cursor-pointer"
                      @click.stop="previewEmail(row.id)"
                    />
                  </template>
                </data-table>
              </div>
            </div>
          </q-tab-panel>

          <!-- Logs Tab -->
          <q-tab-panel name="emails">
            <div class="row q-col-gutter-lg q-mb-none">
              <h4 class="col-12 col-md-6 q-mt-none q-mb-lg">
                {{ $t('field.email', 9) }}
              </h4>
            </div>
            <emails-view :emails="emails" :tags="[`email_plan.id:${emailPlan?.id}`]" in-dialog />
          </q-tab-panel>
        </q-tab-panels>
      </q-form>
    </template>

    <template #footer>
      <template v-if="tab !== 'emails'">
        <dialog-footer>
          <template #left>
            <div v-if="isEdit && !emailPlan?.processed_at">
              <q-btn @click="deleteEmailPlan" outline color="red" :label="$t('form.delete')" />
            </div>
          </template>
          <q-btn
            @click="previewEmail()"
            unelevated
            outline
            color="ugent"
            :icon="iconEye"
            :label="$t('form.preview_random')"
          />
          <q-btn
            @click="sendTestEmail"
            :loading="sendingTest"
            unelevated
            outline
            color="ugent"
            :icon="iconTest"
            :label="$t('form.email_plan.send_test')"
          />

          <template v-if="!emailPlan?.processed_at">
            <template v-if="!emailPlan || emailPlan.is_draft">
              <!-- Draft Mode -->
              <q-btn
                @click="saveEmailPlan(true)"
                :loading="saving"
                unelevated
                color="ugent"
                :label="isEdit ? $t('form.update_draft') : $t('form.create_draft')"
              />
              <q-btn
                @click="saveEmailPlan(false)"
                :loading="saving"
                outline
                color="ugent"
                :icon="iconSend"
                :label="$t('form.email_plan.send')"
              />
            </template>
            <template v-else>
              <!-- Scheduled Mode -->
              <q-btn
                @click="saveEmailPlan(false)"
                :loading="saving"
                unelevated
                color="ugent"
                :label="$t('form.update')"
              />
              <!-- Cancel sending (revert to draft) -->
              <q-btn
                @click="saveEmailPlan(true)"
                :loading="saving"
                outline
                color="red"
                :icon="iconCancel"
                :label="$t('form.email_plan.cancel_sending')"
              />
            </template>
          </template>
        </dialog-footer>
      </template>
    </template>
  </full-dialog>

  <q-dialog v-model="emailPreviewVisible" position="bottom">
    <full-dialog :title="emailPreviewSubject" :icon="iconEye" class="small" hide-drawer>
      <template #page>
        <div class="q-pa-lg">
          <div v-if="emailPreviewLoading" class="flex flex-center" style="min-height: 200px">
            <q-spinner color="ugent" size="3em" />
          </div>
          <div v-else>
            <q-banner v-if="emailPreviewWarnings.length" class="bg-orange-1 text-orange-9 q-mb-md rounded-borders">
              <template #avatar>
                <q-icon name="sym_o_warning" />
              </template>
              <div class="text-caption">
                <div v-for="w in emailPreviewWarnings" :key="w">{{ w }}</div>
              </div>
            </q-banner>
            <markdown-toast-viewer v-model="emailPreviewBody" :source-text="emailPreviewBody" />
          </div>
        </div>
      </template>
    </full-dialog>
  </q-dialog>
</template>

<script setup lang="ts">
import { computed, ref, watch, onMounted } from 'vue';
import { useI18n } from 'vue-i18n';
import { storeToRefs } from 'pinia';
import { debounce } from 'lodash-es';

import { api } from '@/axios';
import { confirm } from '@/dialog';
import { notify } from '@/notify';
import { formatDate } from '@/utils/dates';

import { useStore } from '../../store';
import { useEmailPlanOptions } from './useEmailPlanOptions';

import FullDialog from '@/components/FullDialog.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import EmailsView from '@/components/emails/EmailsView.vue';
import DataTable from '@/components/tables/DataTable.vue';
import DateSelect from '@/components/forms/DateSelect.vue';
import EmailTemplateCheatSheet from '@/components/forms/EmailTemplateCheatSheet.vue';
import MarkdownToastEditor from '@/components/forms/MarkdownToastEditor.vue';
import MarkdownToastViewer from '@/components/forms/MarkdownToastViewer.vue';
import ReadonlyField from '@/components/forms/ReadonlyField.vue';

import { resolvePlanSchema } from './emailContextSchemas';
import { validateTemplateBody } from './validateTemplateBody';

import { iconCancel, iconContacts, iconEdit, iconEmails, iconEmailPlan, iconEye, iconSend, iconTest } from '@/icons';

const { t } = useI18n();
const store = useStore();
const { education, project, emails } = storeToRefs(store);

const emit = defineEmits<{
  close: [];
  'delete:obj': [];
  saved: [];
}>();

const props = defineProps<{
  obj?: EmailPlan | null;
}>();

const tab = ref('content');
const saving = ref(false);
const sendingTest = ref(false);
const previewRecipientsLoading = ref(false);
const recipientPreview = ref<{ recipient_count: number; recipients: UserLastLogin[] } | null>(null);

const recipientColumns = [
  { name: 'name', label: t('field.name'), field: 'name', align: 'left', sortable: true },
  { name: 'email', label: t('field.email'), field: 'email', align: 'left', sortable: true },
  { name: 'last_login', label: t('field.last_login'), field: 'last_login', align: 'left', sortable: true },
  { name: 'actions', label: '', field: 'actions', align: 'right' },
];

const recipientRows = computed(() => {
  if (!recipientPreview.value) return [];
  return recipientPreview.value.recipients.map((base) => ({
    _self: base,
    ...base,
    last_login: base.last_login ? formatDate(base.last_login) : '-',
  }));
});

// Email Preview
const emailPreviewVisible = ref(false);
const emailPreviewLoading = ref(false);
const emailPreviewSubject = ref('');
const emailPreviewBody = ref('');
const emailPreviewWarnings = ref<string[]>([]);

// Maintain a local object to allow switching to edit mode after creation
const localObj = ref<EmailPlan | null>(null);

const isEdit = computed(() => !!localObj.value);
const emailPlan = computed(() => localObj.value);

const statusLabel = computed(() => {
  if (!emailPlan.value) return t('form.email_plan.status.draft'); // New plan is draft
  if (emailPlan.value.processed_at) return t('form.email_plan.status.sent');
  if (!emailPlan.value.is_draft) return t('form.email_plan.status.scheduled');
  return t('form.email_plan.status.draft');
});

// Form data
interface EmailPlanForm {
  subject: string;
  content: string;
  send_at: string;
  is_draft: boolean;
  recipient_filters: {
    target_type: string;
    period_ids?: number[];
    block_ids?: number[];
    discipline_ids?: number[];
    contact_types?: string[];
    missing_self_evaluation?: boolean;
  };
}

const form = ref<EmailPlanForm>({
  subject: '',
  content: '',
  send_at: '',
  is_draft: true,
  recipient_filters: {
    target_type: 'students',
    contact_types: ['mentor', 'admin'],
    period_ids: [],
    block_ids: [],
    discipline_ids: [],
    missing_self_evaluation: false,
  },
});

const formRef = ref<any>(null);

// Options for form selects
const { targetTypeOptions } = useEmailPlanOptions();

// Options for contact types
const contactTypeOptions = computed(() => [
  { label: t('all'), value: 'all' },
  { label: t('mentor', 9), value: 'mentor' },
  { label: t('admin', 9), value: 'admin' },
]);

const contactTypeSelection = computed({
  get: () => {
    const types = form.value.recipient_filters.contact_types;
    if (!types || types.length === 0 || types.length === 2) return 'all';
    return types[0];
  },
  set: (val: string) => {
    if (val === 'all') {
      form.value.recipient_filters.contact_types = ['mentor', 'admin'];
    } else {
      form.value.recipient_filters.contact_types = [val];
    }
  },
});

/** Context schema for the CheatSheet, derived from the plan's target_type. */
const planContextSchema = computed(() => resolvePlanSchema(form.value.recipient_filters.target_type));

const blockOptions = computed(() => {
  // Dedup blocks from periods
  const blocks = new Map();
  project.value?.periods?.forEach((period: any) => {
    // Use nested Block info from store structure (period.ProgramInternship.Block)
    const block = period.ProgramInternship?.Block;

    if (block?.id && !blocks.has(block.id)) {
      blocks.set(block.id, {
        label: block.name || `Block ${block.id}`,
        value: block.id,
      });
    }
  });

  const options = Array.from(blocks.values()).sort((a: any, b: any) => a.label.localeCompare(b.label));
  const currentSelection = form.value?.recipient_filters?.block_ids || [];

  if (currentSelection.length === 1) {
    return options.map((opt: any) => ({
      ...opt,
      disable: opt.value === currentSelection[0],
    }));
  }
  return options;
});

const periodOptions = computed(() => {
  const options =
    project.value?.periods
      ?.map((period: any) => ({
        label: period.full_name,
        value: period.id,
      }))
      .sort((a: any, b: any) => a.label.localeCompare(b.label)) || [];

  const currentSelection = form.value?.recipient_filters?.period_ids || [];
  if (currentSelection.length === 1) {
    return options.map((opt: any) => ({
      ...opt,
      disable: opt.value === currentSelection[0],
    }));
  }
  return options;
});

const disciplineOptions = computed(() => {
  const currentSelection = form.value?.recipient_filters?.discipline_ids || [];
  const options =
    education.value?.disciplines?.map((discipline: any) => ({
      label: discipline.name,
      value: discipline.id,
    })) || [];

  if (currentSelection.length === 1) {
    return options.map((opt: any) => ({
      ...opt,
      disable: opt.value === currentSelection[0],
    }));
  }
  return options;
});

watch(
  blockOptions,
  (options) => {
    if (
      options.length > 0 &&
      (!form.value.recipient_filters.block_ids || form.value.recipient_filters.block_ids.length === 0)
    ) {
      // Only auto-select if we are in create mode
      if (!localObj.value) {
        form.value.recipient_filters.block_ids = options.map((o) => o.value);
      }
    }
  },
  { immediate: true },
);

// Auto-select all options by default when they become available
watch(
  periodOptions,
  (options) => {
    if (
      options.length > 0 &&
      (!form.value.recipient_filters.period_ids || form.value.recipient_filters.period_ids.length === 0)
    ) {
      // Only auto-select if we are in create mode (no ID on obj)
      if (!localObj.value) {
        form.value.recipient_filters.period_ids = options.map((o) => o.value);
      }
    }
  },
  { immediate: true },
);

watch(
  disciplineOptions,
  (options) => {
    if (
      options.length > 0 &&
      (!form.value.recipient_filters.discipline_ids || form.value.recipient_filters.discipline_ids.length === 0)
    ) {
      // Only auto-select if we are in create mode
      if (!localObj.value) {
        form.value.recipient_filters.discipline_ids = options.map((o) => o.value);
      }
    }
  },
  { immediate: true },
);

const showContactFilters = computed(() => {
  return ['contacts', 'contacts_with_internship', 'contacts_with_availability'].includes(
    form.value.recipient_filters.target_type,
  );
});

const showBlockFilter = computed(() => {
  return form.value.recipient_filters.target_type === 'students' && blockOptions.value.length > 0;
});

const showPeriodFilter = computed(() => {
  // Show periods for:
  // - students_with_internship (as Internship Period filter)
  // - contacts_with_internship (as Internship Period filter)
  // - contacts_with_availability (as Availability Period filter)
  // Hide for:
  // - contacts (general)
  // - students (uses Blocks)
  const type = form.value.recipient_filters.target_type;
  return (
    ['students_with_internship', 'contacts_with_internship', 'contacts_with_availability'].includes(type) &&
    periodOptions.value.length > 0
  );
});
const showDisciplineFilter = computed(() => {
  return form.value.recipient_filters.target_type === 'students_with_internship';
});

// Watch for target type changes to reset filters
watch(
  () => form.value.recipient_filters.target_type,
  (newType, oldType) => {
    if (newType === oldType) return;

    // Reset filters
    form.value.recipient_filters.period_ids = [];
    form.value.recipient_filters.block_ids = [];
    form.value.recipient_filters.discipline_ids = [];
    form.value.recipient_filters.contact_types = ['mentor', 'admin'];
    form.value.recipient_filters.missing_self_evaluation = false;

    // Apply defaults for new type
    // Since options are stable, we can set them immediately
    if (newType === 'students') {
      form.value.recipient_filters.block_ids = blockOptions.value.map((o) => o.value);
    } else if (
      ['students_with_internship', 'contacts_with_internship', 'contacts_with_availability'].includes(newType)
    ) {
      form.value.recipient_filters.period_ids = periodOptions.value.map((o) => o.value);
      if (newType === 'students_with_internship') {
        form.value.recipient_filters.discipline_ids = disciplineOptions.value.map((o) => o.value);
      }
    }
  },
);

async function previewEmail(recipientId?: number) {
  if (!project.value) return;

  emailPreviewVisible.value = true;
  emailPreviewLoading.value = true;

  try {
    const endpoint = props.obj?.self
      ? `${props.obj.self}render_preview/`
      : `${project.value.rel_email_plans}render_preview/`;

    const data = {
      subject: form.value.subject,
      content: form.value.content,
      recipient_filters: form.value.recipient_filters,
      recipient_id: typeof recipientId === 'number' ? recipientId : undefined,
    };

    const response = await api.post(endpoint, data);
    emailPreviewSubject.value = response.data.rendered_subject;
    emailPreviewBody.value = response.data.rendered_body;

    // Warn-only validation, client-side, against the plan's resolved schema + project file types.
    const schema = resolvePlanSchema(form.value.recipient_filters.target_type);
    const projectFileCodes = (project.value?.configuration?.file_types || []).map((ft: any) => ft.code);
    const placesFileCodes = (project.value?.configuration?.places?.file_types || []).map((ft: any) => ft.code);
    const docCodes = (project.value?.document_types || []).map((dt: any) => dt.code);
    emailPreviewWarnings.value = validateTemplateBody(`${form.value.subject}\n${form.value.content}`, schema, {
      project_file_type_codes: projectFileCodes,
      places_file_type_codes: placesFileCodes,
      document_type_codes: docCodes,
    });
  } catch (error) {
    notify.error(t('form.email_plan.error_rendering'));
    emailPreviewWarnings.value = [];
  } finally {
    emailPreviewLoading.value = false;
  }
}

// Initialize form when dialog opens
watch(
  () => props.obj,
  (val) => {
    localObj.value = val ? { ...val } : null;
    initializeForm();
  },
  { immediate: true },
);

function initializeForm() {
  if (localObj.value) {
    // Edit mode
    const filters: any = { ...localObj.value.recipient_filters };

    // Migrate legacy target types
    if (filters.target_type === 'mentors') {
      filters.target_type = 'contacts';
      filters.contact_types = ['mentor'];
    } else if (filters.target_type === 'place_admins') {
      filters.target_type = 'contacts';
      filters.contact_types = ['admin'];
    } else if (filters.target_type === 'contacts' && !filters.contact_types) {
      filters.contact_types = ['mentor', 'admin'];
    }

    // Migrate period_ids to block_ids for students
    if (
      filters.target_type === 'students' &&
      (!filters.block_ids || filters.block_ids.length === 0) &&
      filters.period_ids &&
      filters.period_ids.length > 0
    ) {
      const blockIds = new Set<number>();
      project.value?.periods?.forEach((period: any) => {
        if (filters.period_ids.includes(period.id)) {
          const block = period.ProgramInternship?.Block;
          if (block?.id) {
            blockIds.add(block.id);
          }
        }
      });
      filters.block_ids = Array.from(blockIds);
      filters.period_ids = [];
    }

    form.value = {
      subject: localObj.value.subject,
      content: localObj.value.content,
      send_at: localObj.value.send_at?.slice(0, 16) || '', // Fix datetime-local display
      is_draft: localObj.value.is_draft,
      recipient_filters: filters as any,
    };
  } else {
    // Create mode
    const now = new Date();
    const defaultSendTime = new Date(now.getTime() + 60 * 60 * 1000);

    const defaultBlocks = blockOptions.value.length > 0 ? blockOptions.value.map((o) => o.value) : [];

    form.value = {
      subject: '',
      content: '',
      send_at: defaultSendTime.toISOString().slice(0, 16),
      is_draft: true,
      recipient_filters: {
        target_type: 'students',
        contact_types: ['mentor', 'admin'],
        period_ids: [],
        block_ids: defaultBlocks,
        discipline_ids: [],
        missing_self_evaluation: false,
      },
    };
  }

  recipientPreview.value = null;
}

const debouncedPreviewRecipients = debounce(previewRecipients, 500);

watch(
  () => form.value.recipient_filters.target_type,
  () => {
    recipientPreview.value = null;
  },
);

watch(
  () => form.value.recipient_filters,
  () => {
    previewRecipientsLoading.value = true;
    debouncedPreviewRecipients();
  },
  { deep: true },
);

// Trigger initial load when switching to recipients tab
watch(tab, (newTab) => {
  if (newTab === 'recipients' && !recipientPreview.value) {
    previewRecipients();
  }
});

async function previewRecipients() {
  if (!project.value) return;

  previewRecipientsLoading.value = true;
  try {
    const endpoint = localObj.value?.self
      ? `${localObj.value.self}preview_recipients/`
      : `${project.value.rel_email_plans}preview_filters/`;

    // Always send current filters to preview against
    const data = { recipient_filters: form.value.recipient_filters };

    const response = await api.post(endpoint, data);
    recipientPreview.value = response.data;
  } catch (error) {
    notify.error(t('form.email_plan.error_previewing_recipients'));
  } finally {
    previewRecipientsLoading.value = false;
  }
}

async function sendTestEmail() {
  if (!project.value) return;

  sendingTest.value = true;
  try {
    const endpoint = localObj.value?.self
      ? `${localObj.value.self}send_test/`
      : `${project.value.rel_email_plans}send_test/`;

    // Always send current form data
    const data = {
      subject: form.value.subject,
      content: form.value.content,
      recipient_filters: form.value.recipient_filters,
    };

    const response = await api.post(endpoint, data);
    notify.success(t('email_plan.test_sent', { email: response.data.to }));
  } catch (error) {
    notify.error(t('error_sending_test_email'));
  } finally {
    sendingTest.value = false;
  }
}

function cleanFilters(filters: any) {
  const cleaned = { ...filters };
  const type = cleaned.target_type;

  // Cleanup based on target type
  if (type === 'students') {
    delete cleaned.period_ids;
    delete cleaned.discipline_ids;
    delete cleaned.contact_types;
    delete cleaned.missing_self_evaluation;
  } else if (type === 'students_with_internship') {
    delete cleaned.block_ids;
    delete cleaned.contact_types;
  } else if (type === 'contacts') {
    delete cleaned.block_ids;
    delete cleaned.period_ids;
    delete cleaned.discipline_ids;
    delete cleaned.missing_self_evaluation;
  } else if (['contacts_with_availability', 'contacts_with_internship'].includes(type)) {
    delete cleaned.block_ids;
    delete cleaned.discipline_ids;
    delete cleaned.missing_self_evaluation;
  }

  return cleaned;
}

async function saveEmailPlan(asDraft: boolean = true) {
  if (!project.value) return;

  // Update draft status based on action
  form.value.is_draft = asDraft;

  if (!asDraft) {
    // If scheduling/sending, ensure date is future enough
    // But if date is already set by user, we trust it (validation will catch if too soon)
    // If not set or invalid, backend validation handles it
    // The previous logic forced a time for "Send Now" but here we have a date picker.
    // Let's assume the user has picked a date or we use current + 5min if empty?
    // Validation 'validateSendTime' requires a value.
    // If user clicks "Schedule/Send" and date is empty, form validation will fail.
  }

  const valid = await formRef.value?.validate();
  if (!valid) return;

  saving.value = true;
  try {
    const data = {
      subject: form.value.subject,
      content: form.value.content,
      send_at: form.value.send_at,
      is_draft: form.value.is_draft,
      recipient_filters: cleanFilters(form.value.recipient_filters),
    };

    if (isEdit.value && localObj.value) {
      const response = await api.put(localObj.value.self, data);
      notify.success(asDraft ? t('form.email_plan.updated') : t('form.email_plan.scheduled'));
      store.updateObj('emailPlan', response.data);

      // Update local object immediately to reflect status change in UI
      localObj.value = response.data;
    } else {
      const response = await api.post(project.value.rel_email_plans, data);
      notify.success(asDraft ? t('form.email_plan.created') : t('form.email_plan.scheduled'));
      store.createObj('emailPlan', response.data);

      // Update local object to switch to edit mode
      localObj.value = response.data;
    }
  } catch (error) {
    notify.error(t('form.email_plan.error_saving'));
  } finally {
    saving.value = false;
  }
}

function deleteEmailPlan() {
  if (!localObj.value) return;

  confirm(t('form.email_plan.confirm_delete', { subject: localObj.value.subject }), () => {
    api
      .delete(localObj.value!.self)
      .then(() => {
        notify.success(t('form.email_plan.deleted'));
        store.deleteObj('emailPlan', localObj.value!);
        emit('delete:obj');
        close();
      })
      .catch(() => {
        notify.error(t('form.email_plan.error_deleting'));
      });
  });
}

function close() {
  emit('close');
}

onMounted(() => {
  initializeForm();
});
</script>
