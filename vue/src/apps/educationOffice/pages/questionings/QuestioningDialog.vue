<template>
  <full-dialog :icon="iconQuestioning" :title="$t('questioning')">
    <template #menu>
      <q-list :dense="$q.screen.gt.sm" class="q-mt-xs">
        <q-item-label header>{{ $t('progress') }}</q-item-label>
        <q-item clickable @click="tab = 'responses'" :active="tab == 'responses'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconResponses" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('response', 9) }}</q-item-section>
        </q-item>
        <q-item clickable @click="tab = 'pending'" :active="tab == 'pending'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconResponsesPending" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('pending') }}</q-item-section>
        </q-item>
        <q-item clickable @click="tab = 'documents'" :active="tab == 'documents'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconFiles" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('document', 9) }}</q-item-section>
        </q-item>
        <q-item
          v-if="obj.type == 'student_tops'"
          clickable
          @click="tab = 'planner'"
          :active="tab == 'planner'"
          active-class="bg-ugent text-white"
        >
          <q-item-section avatar>
            <q-icon :name="iconRobot" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('planner') }}</q-item-section>
        </q-item>
        <q-item-label header>{{ $t('configuration') }}</q-item-label>
        <q-item clickable @click="tab = 'preview'" :active="tab == 'preview'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconFormDefinition" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('form_definition') }}</q-item-section>
        </q-item>
        <q-item clickable @click="tab = 'email'" :active="tab == 'email'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconEmailSettings" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('email_template') }}</q-item-section>
          <q-item-section v-if="!hasEmail" side style="padding-left: 0">
            <q-icon :name="iconTableCheckPending" color="orange" size="12px" />
          </q-item-section>
        </q-item>
        <q-item-label header>Logs</q-item-label>
        <q-item clickable @click="tab = 'emails'" :active="tab == 'emails'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconEmails" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('field.email', 9) }}</q-item-section>
        </q-item>
      </q-list>
    </template>
    <template #page>
      <q-tab-panels v-model="tab" class="q-pb-lg">
        <q-tab-panel name="responses">
          <div class="row q-col-gutter-sm q-mb-lg">
            <h4 class="col-12 col-md-3 q-mt-none q-mb-none">
              {{ $t('response', 9) }} ({{ responses.length }}/{{ targetObjectsLength }})
            </h4>
          </div>
          <responded-project-places-table
            v-if="props.obj.target_group.startsWith('project_places')"
            :responses="responses"
          />
          <responded-students-table v-if="props.obj.target_group.startsWith('students')" :responses="responses" />
        </q-tab-panel>
        <q-tab-panel name="pending">
          <div class="row q-col-gutter-sm q-mb-lg">
            <h4 class="col-12 col-md-3 q-mt-none q-mb-none">
              {{ $t('pending', 9) }} ({{ objectsPendingResponse.length }}/{{ targetObjectsLength }})
            </h4>
          </div>
          <pending-project-places-table
            v-if="props.obj.target_group.startsWith('project_places')"
            :questioning="props.obj"
            :project-places="objectsPendingResponse as ProjectPlace[]"
            :show-actions="hasEmail"
          />
          <pending-students-table
            v-if="props.obj.target_group.startsWith('students')"
            :questioning="props.obj"
            :students="objectsPendingResponse as Student[]"
            :show-actions="hasEmail"
          />
        </q-tab-panel>
        <q-tab-panel name="documents">
          <div class="row q-col-gutter-sm">
            <h4 class="col-12 col-md-3 q-mt-none q-mb-lg">{{ $t('document', 9) }}</h4>
          </div>
          <div class="row q-col-gutter-sm">
            <auto-file-cards :auto-files="autoFiles" />
          </div>
        </q-tab-panel>
        <q-tab-panel name="planner">
          <div class="row q-col-gutter-sm q-mb-sm">
            <h4 class="col-12 col-md-3 q-mt-none q-mb-none">{{ $t('planner') }}</h4>
          </div>
          <planner-view :questioning="obj" :students="targetObjects as Student[]" :project-places="projectPlaces" />
        </q-tab-panel>
        <q-tab-panel name="email">
          <div class="row q-col-gutter-sm">
            <h4 class="col-12 col-md-3 q-mt-none q-mb-none">{{ $t('email_template') }}</h4>
            <div class="col-12 col-md text-right ugent__create-btn">
              <q-btn
                unelevated
                :color="obj.disable_automatic_emails ? 'red-1' : 'blue-1'"
                :class="obj.disable_automatic_emails ? 'text-red' : 'text-ugent'"
              >
                <q-toggle
                  v-model="obj.disable_automatic_emails"
                  :label="
                    obj.disable_automatic_emails
                      ? `&nbsp;${$t('form.questioning.automatic_emails_disabled')}`
                      : `&nbsp;${$t('form.questioning.automatic_emails_enabled')}`
                  "
                  :true-value="false"
                  :false-value="true"
                  class="q-pr-md"
                />
              </q-btn>
            </div>
          </div>
          <q-input v-model="obj.email_subject" dense :label="$t('field.subject')" class="q-mb-md" />
          <email-template-cheat-sheet :project="project" :context-schema="questioningContextSchema" class="q-mb-md" />
          <markdown-toast-editor v-model="obj.email_body" />
        </q-tab-panel>
        <q-tab-panel name="preview">
          <div class="row q-col-gutter-sm q-mb-lg">
            <h4 class="col-12 col-md q-mt-none q-mb-none">{{ $t('form_definition') }}</h4>
          </div>
          <div class="row q-col-gutter-y-sm q-col-gutter-x-lg">
            <readonly-field
              :label="$t('target_group')"
              :value="obj.target_group"
              class="col-12"
              :class="{ 'col-md': obj.type === 'student_tops' }"
            />
            <q-input
              v-if="obj.type === 'student_tops'"
              v-model.number="numTops"
              :label="$t('field.tops')"
              type="number"
              min="1"
              max="20"
              class="col-12 col-md-6"
              dense
              :disable="responses.length > 0"
            />
            <date-select v-model="obj.start_at" :label="$t('field.start')" type="datetime" class="col-12 col-md-6" />
            <date-select v-model="obj.end_at" :label="$t('field.end')" type="datetime" class="col-12 col-md-6" />
            <translated-input
              v-model="taskTitle"
              v-model:active-lang="activeLang"
              :label="$t('field.title')"
              class="col-12 col-md-6"
            />
            <translated-input
              v-model="taskCta"
              v-model:active-lang="activeLang"
              :label="$t('field.cta')"
              class="col-12 col-md-6"
            />
            <translated-input
              v-model="taskDescription"
              v-model:active-lang="activeLang"
              :label="$t('field.description')"
              type="textarea"
              autogrow
              class="col-12"
            />
            <p
              v-if="obj.type === 'student_tops' && obj.places_pdf"
              class="text-caption text-grey-7 q-mt-sm q-mb-none col-12"
            >
              {{ $t('questionings.description_token_hint', { token: QUESTIONING_PLACES_PDF_TOKEN }) }}
            </p>
          </div>
          <questioning-task-box
            :questionings="[obj]"
            :preview-mode="true"
            :show-header="false"
            :preview-lang="activeLang"
            class="q-my-xl"
          />
        </q-tab-panel>
        <q-tab-panel name="emails">
          <div class="row q-col-gutter-lg q-mb-none">
            <h4 class="col-12 col-md-6 q-mt-none q-mb-lg">
              {{ $t('field.email', 9) }}
            </h4>
          </div>
          <emails-view :emails="emails" :tags="[`questioning.id:${obj.id}`]" in-dialog />
        </q-tab-panel>
      </q-tab-panels>
    </template>
    <template #footer>
      <dialog-footer v-if="tab == 'email'">
        <q-btn
          @click="previewEmail"
          unelevated
          outline
          color="ugent"
          :icon="iconEye"
          :label="$t('form.preview_random')"
        />
        <form-btn
          @click="saveEmail"
          :loading="savingEmail"
          unelevated
          color="ugent"
          :label="$t('form.email_template.save')"
        />
      </dialog-footer>
      <dialog-footer v-if="tab == 'preview'">
        <q-btn
          @click="formPreviewVisible = true"
          unelevated
          outline
          color="ugent"
          :icon="iconEye"
          :label="$t('form.preview_form')"
          class="q-mr-sm"
        />
        <form-btn
          @click="saveFormDefinition"
          :loading="savingFormDefinition"
          unelevated
          color="ugent"
          :label="$t('form.form_definition.save')"
        />
      </dialog-footer>
    </template>
  </full-dialog>

  <q-dialog v-model="formPreviewVisible">
    <questioning-form-tester :questioning="obj" :preview-lang="activeLang" />
  </q-dialog>

  <q-dialog v-model="previewVisible" position="bottom">
    <full-dialog :title="previewSubject" :icon="iconEye" class="small" hide-drawer>
      <template #page>
        <div class="q-pa-lg">
          <div v-if="previewLoading" class="flex flex-center" style="min-height: 200px">
            <q-spinner color="ugent" size="3em" />
          </div>
          <div v-else>
            <markdown-toast-viewer :source-text="previewBody" model-value="" />
          </div>
        </div>
      </template>
    </full-dialog>
  </q-dialog>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios.ts';
import { notify } from '@/notify';
import { useStore } from '../../store.js';

import FullDialog from '@/components/FullDialog.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import EmailsView from '@/components/emails/EmailsView.vue';
import MarkdownToastEditor from '@/components/forms/MarkdownToastEditor.vue';
import MarkdownToastViewer from '@/components/forms/MarkdownToastViewer.vue';
import EmailTemplateCheatSheet from '@/components/forms/EmailTemplateCheatSheet.vue';
import AutoFileCards from '@/components/rel/AutoFileCards.vue';
import PendingProjectPlacesTable from './sections/PendingProjectPlacesTable.vue';
import PendingStudentsTable from './sections/PendingStudentsTable.vue';
import PlannerView from './sections/PlannerView.vue';
import ReadonlyField from '@/components/forms/ReadonlyField.vue';
import RespondedProjectPlacesTable from './sections/RespondedProjectPlacesTable.vue';
import RespondedStudentsTable from './sections/RespondedStudentsTable.vue';
import DateSelect from '@/components/forms/DateSelect.vue';
import TranslatedInput from '@/components/forms/TranslatedInput.vue';
import QuestioningTaskBox from '@/components/tasks/QuestioningTaskBox.vue';
import QuestioningFormTester from '@/components/custom_forms/QuestioningFormTester.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import { resolveQuestioningSchema } from './questioningContextSchemas';
import { QUESTIONING_PLACES_PDF_TOKEN } from '@/utils/questionings';

import {
  iconEmails,
  iconEmailSettings,
  iconEye,
  iconFiles,
  iconFormDefinition,
  iconResponsesPending,
  iconQuestioning,
  iconResponses,
  iconRobot,
  iconTableCheckPending,
} from '@/icons';

const props = defineProps<{
  obj: Questioning;
}>();

const emit = defineEmits<{
  'delete:obj': [];
  saved: [];
}>();

const { t, locale } = useI18n();
const store = useStore();
const { emails, projectPlaces, projectStudents, project } = storeToRefs(store);

const questioningContextSchema = computed(() => resolveQuestioningSchema(obj.value.target_group));

const responses = ref<CustomFormResponse[]>([]);
const tab = ref('responses');
const obj = ref<Questioning>(props.obj);
const savingEmail = ref<boolean>(false);
const savingFormDefinition = ref<boolean>(false);

const previewVisible = ref<boolean>(false);
const formPreviewVisible = ref<boolean>(false);
const previewSubject = ref<string>('');
const previewBody = ref<string>('');
const previewLoading = ref<boolean>(false);

const activeLang = ref(locale.value);

const taskTitle = computed({
  get: () => (obj.value.form_definition as any)?.title || { nl: '', en: '' },
  set: (value: { nl?: string; en?: string }) => {
    if (!obj.value.form_definition) obj.value.form_definition = {} as any;
    (obj.value.form_definition as any).title = value;
  },
});

const taskCta = computed({
  get: () => (obj.value.form_definition as any)?.task_cta || { nl: '', en: '' },
  set: (value: { nl?: string; en?: string }) => {
    if (!obj.value.form_definition) obj.value.form_definition = {} as any;
    (obj.value.form_definition as any).task_cta = value;
  },
});

const taskDescription = computed({
  get: () => (obj.value.form_definition as any)?.description || { nl: '', en: '' },
  set: (value: { nl?: string; en?: string }) => {
    if (!obj.value.form_definition) obj.value.form_definition = {} as any;
    (obj.value.form_definition as any).description = value;
  },
});

const numTops = computed({
  get: () => (obj.value.form_definition as any)?.num_tops || 3,
  set: (value: number) => {
    if (!obj.value.form_definition) obj.value.form_definition = {} as any;
    (obj.value.form_definition as any).num_tops = value;
  },
});

const autoFiles = computed<AutoFile[]>(() => [
  {
    description: 'Antwoorden',
    url: `/files/q/${obj.value.id}.pdf`,
    tags: [],
  },
  {
    description: 'Antwoorden',
    url: `/files/q/${obj.value.id}.xlsx`,
    tags: [],
  },
]);

const hasEmail = computed(() => !!obj.value.email_subject && !!obj.value.email_body);
const responseObjectIds = computed<Set<number>>(() => new Set(responses.value.map((response) => response.object_id)));
const targetObjects = computed(() => {
  if (!props.obj) return [];
  if (props.obj.target_group.startsWith('students')) {
    return projectStudents.value.filter((student) => props.obj.target_object_ids?.includes(student.id)) as Student[];
  }
  if (props.obj.target_group.startsWith('project_places')) {
    return projectPlaces.value.filter((place) => props.obj.target_object_ids?.includes(place.id)) as ProjectPlace[];
  }
  return [];
});
const targetObjectsLength = computed(() => props.obj.target_object_ids?.length);

const objectsPendingResponse = computed(() => {
  return targetObjects.value.filter((object) => !responseObjectIds.value.has(object.id));
});

function previewEmail() {
  if (!obj.value || !obj.value.id) return;
  previewVisible.value = true;
  previewLoading.value = true;

  const endpoint = obj.value.self + 'render_email/';

  const payload: any = { email_subject: obj.value.email_subject, email_body: obj.value.email_body };

  if (obj.value.target_group?.includes('students') && projectStudents.value?.length) {
    const student = projectStudents.value[Math.floor(Math.random() * projectStudents.value.length)];
    payload.student_id = student.id;
  } else if (obj.value.target_group?.includes('project_places') && projectPlaces.value?.length) {
    const place = projectPlaces.value[Math.floor(Math.random() * projectPlaces.value.length)];
    payload.project_place_id = place.id;
  }

  api
    .post(endpoint, payload)
    .then((res) => {
      previewSubject.value = res.data.rendered_subject;
      previewBody.value = res.data.rendered_body;
    })
    .catch((err) => {
      notify.error('Error rendering preview: ' + err);
      previewSubject.value = '';
      previewBody.value = '';
    })
    .finally(() => {
      previewLoading.value = false;
    });
}

function saveEmail() {
  if (savingEmail.value) return;

  savingEmail.value = true;
  api
    .patch(obj.value.self, {
      email_subject: obj.value.email_subject,
      email_body: obj.value.email_body,
      disable_automatic_emails: obj.value.disable_automatic_emails,
    })
    .then(() => {
      notify.success(t('form.questioning.saved'));
      store.updateObj('questioning', obj.value);
    })
    .finally(() => {
      savingEmail.value = false;
    });
}

function saveFormDefinition() {
  if (savingFormDefinition.value) return;

  savingFormDefinition.value = true;
  api
    .patch(obj.value.self, {
      start_at: obj.value.start_at,
      end_at: obj.value.end_at,
      form_definition: obj.value.form_definition,
    })
    .then(() => {
      notify.success(t('form.form_definition.saved'));
      store.updateObj('questioning', obj.value);
    })
    .catch(() => {
      notify.error('Failed to save form definition');
    })
    .finally(() => {
      savingFormDefinition.value = false;
    });
}

async function fetchResponses() {
  const { data } = await api.get<CustomFormResponse[]>(props.obj.rel_responses);
  responses.value = data.map((response) => {
    return {
      ...response,
      _object: targetObjects.value.find((object) => object.id === response.object_id),
    };
  });
}

fetchResponses();

watch(
  () => props.obj,
  () => {
    tab.value = 'responses';
  },
);
</script>
