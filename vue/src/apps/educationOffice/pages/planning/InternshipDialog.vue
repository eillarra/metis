<template>
  <full-dialog :icon="iconInternship" :title="internshipName">
    <template #menu>
      <q-list :dense="$q.screen.gt.sm" class="q-mt-xs">
        <q-item-label header>{{ $t('internship') }}</q-item-label>
        <q-item clickable @click="tab = 'info'" :active="tab == 'info'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconInfo" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>Info</q-item-section>
        </q-item>
        <q-item
          clickable
          :disable="!hasStarted"
          @click="tab = 'timesheets'"
          :active="tab == 'timesheets'"
          active-class="bg-ugent text-white"
        >
          <q-item-section avatar>
            <q-icon :name="iconTimesheet" size="xs"></q-icon>
          </q-item-section>
          <q-item-section v-if="internshipTimesheetForm">{{ $t('logbook') }}</q-item-section>
          <q-item-section v-else>{{ $t('timesheet', 9) }}</q-item-section>
        </q-item>
        <q-item
          clickable
          :disable="!hasStarted"
          @click="tab = 'evaluations'"
          :active="tab == 'evaluations'"
          active-class="bg-ugent text-white"
        >
          <q-item-section avatar>
            <q-icon :name="iconEvaluations" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('evaluation', 9) }}</q-item-section>
        </q-item>
        <q-item clickable @click="tab = 'documents'" :active="tab == 'documents'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconFiles" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('document', 9) }}</q-item-section>
        </q-item>
        <q-item-label header>{{ $t('contact', 9) }}</q-item-label>
        <q-item
          clickable
          :disable="!obj.Place"
          @click="tab = 'mentors'"
          :active="tab == 'mentors'"
          active-class="bg-ugent text-white"
        >
          <q-item-section avatar>
            <q-icon :name="iconMentors" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('mentor', 9) }}</q-item-section>
        </q-item>
        <q-item
          clickable
          @click="tab = 'supervisors'"
          :active="tab == 'supervisors'"
          active-class="bg-ugent text-white"
        >
          <q-item-section avatar>
            <q-icon :name="iconSupervisor" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('supervisor', 9) }}</q-item-section>
        </q-item>
        <q-item-label header>{{ $t('other') }}</q-item-label>
        <q-item clickable @click="tab = 'actions'" :active="tab == 'actions'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconActions" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('action', 9) }}</q-item-section>
        </q-item>
        <q-item
          clickable
          @click="tab = 'internship_history'"
          :active="tab == 'internship_history'"
          active-class="bg-ugent text-white"
        >
          <q-item-section avatar>
            <q-icon :name="iconTrack" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('track') }}</q-item-section>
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
        <q-tab-panel name="info">
          <div class="row q-col-gutter-xl">
            <div class="col-12 col-md-8">
              <div class="q-gutter-sm">
                <readonly-field :label="$t('project')" :value="projectName" />
                <readonly-field :label="$t('student')" :value="obj.Student?.User?.name || '-'" />
                <readonly-field :label="$t('field.email')" :value="obj.Student?.User?.email || '-'" />
                <div class="row q-col-gutter-lg q-pt-sm q-pl-sm">
                  <period-select
                    v-model="obj.period"
                    :periods="filteredPeriods"
                    :label="$t('period')"
                    class="col-12 col-md"
                  />
                  <discipline-select
                    v-if="education"
                    v-model="obj.discipline"
                    :disciplines="education.disciplines"
                    :label="$t('discipline')"
                    class="col-12 col-md"
                  />
                </div>
                <div class="row q-col-gutter-lg q-pt-sm q-pl-sm">
                  <date-select
                    v-model="obj.start_date"
                    :label="$t('field.start_date')"
                    clearable
                    class="col-12 col-md"
                  />
                  <date-select v-model="obj.end_date" :label="$t('field.end_date')" clearable class="col-12 col-md" />
                </div>
                <div class="row q-col-gutter-lg q-pt-sm q-pl-sm">
                  <q-input
                    v-model.number="obj.config.intermediate_evaluations"
                    type="number"
                    :label="evaluationLabel"
                    min="0"
                    max="10"
                    clearable
                    dense
                    class="col-12 col-md"
                  />
                </div>
              </div>
              <breaks-list
                v-model="obj.breaks"
                :internship-start-date="obj.start_date"
                :internship-end-date="obj.end_date"
              />
            </div>
            <div class="col-12 col-md">
              <place-box :place="obj.Place as Place"></place-box>
            </div>
          </div>
        </q-tab-panel>
        <q-tab-panel name="mentors">
          <mentors-view editable :obj="obj" @update:obj="(obj: Internship) => updateObj(obj)" />
        </q-tab-panel>
        <q-tab-panel name="supervisors">
          <supervisors-view editable :obj="obj" @update:obj="(obj: Internship) => updateObj(obj)" />
        </q-tab-panel>
        <q-tab-panel name="timesheets">
          <timesheets-view :internship="obj" :custom-title="internshipTimesheetForm ? $t('logbook') : undefined" />
        </q-tab-panel>
        <q-tab-panel name="evaluations">
          <evaluations-view :internship="obj" show-points />
        </q-tab-panel>
        <q-tab-panel name="documents">
          <files-view
            :api-endpoint="obj.rel_files"
            :type-options="internshipFileTypes"
            :visibility-options="['place', 'student']"
            :auto-files="autoFiles"
          />
        </q-tab-panel>
        <q-tab-panel name="actions">
          <internship-actions :internship="obj" />
        </q-tab-panel>
        <q-tab-panel name="emails">
          <div class="row q-col-gutter-lg q-mb-none">
            <h4 class="col-12 col-md-6 q-mt-none q-mb-lg">
              {{ $t('field.email', 9) }}
            </h4>
          </div>
          <emails-view :emails="emails" :tags="[`internship.id:${obj.id}`]" />
        </q-tab-panel>
        <q-tab-panel name="internship_history">
          <internship-history
            v-if="obj.Student"
            :student="obj.Student"
            :has-certificate="hasCertificate"
            :current-internship-id="obj.id"
          />
        </q-tab-panel>
        <q-tab-panel name="updated_by">
          <updated-by-view :obj="obj" />
        </q-tab-panel>
      </q-tab-panels>
    </template>
    <template #footer>
      <dialog-footer v-if="tab == 'info'">
        <template #left>
          <form-btn
            v-if="obj.status === 'preplanning' && obj.project_place"
            @click="deletePlaceAssignment"
            :loading="deletingPlace"
            outline
            color="red"
            :label="$t('form.internship.delete_place')"
          />
        </template>
        <form-btn @click="save" :loading="saving" unelevated color="ugent" :label="$t('form.internship.save')" />
      </dialog-footer>
    </template>
  </full-dialog>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { confirm } from '@/dialog';
import { notify } from '@/notify';
import { get_internship_auto_files } from '@/utils/files.js';

import { useStore } from '../../store.js';

import FullDialog from '@/components/FullDialog.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import PlaceBox from '@/components/PlaceBox.vue';
import EmailsView from '@/components/emails/EmailsView.vue';
import DateSelect from '@/components/forms/DateSelect.vue';
import DisciplineSelect from '@/components/forms/DisciplineSelect.vue';
import ReadonlyField from '@/components/forms/ReadonlyField.vue';
import UpdatedByView from '@/components/forms/UpdatedByView.vue';
import FilesView from '@/components/rel/FilesView.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';
import EvaluationsView from '@/components/stages/EvaluationsView.vue';
import MentorsView from '@/components/stages/MentorsView.vue';
import TimesheetsView from '@/components/stages/TimesheetsView.vue';
import BreaksList from '../../components/BreaksList.vue';
import PeriodSelect from '../../components/PeriodSelect.vue';
import SupervisorsView from '../../components/SupervisorsView.vue';
import InternshipActions from './InternshipActions.vue';
import InternshipHistory from './InternshipHistory.vue';

import {
  iconActions,
  iconEmails,
  iconEvaluations,
  iconFiles,
  iconInfo,
  iconInternship,
  iconMentors,
  iconTrack,
  iconSupervisor,
  iconTimesheet,
} from '@/icons';

defineEmits(['delete:obj']);

const props = defineProps<{
  obj: Internship;
}>();

const { t } = useI18n();
const store = useStore();
const { education, project, emails } = storeToRefs(store);

const internshipFileTypes = computed<FileTypeOption[]>(() => [
  {
    value: 'afwezigheidattest',
    label: t('form.file.type.afwezigheidattest'),
    visibility: ['student'],
    date_select: true,
  },
]);

const obj = ref<Internship>({
  ...props.obj,
  config: props.obj.config || {},
});
const tab = ref<string>('info');
const saving = ref<boolean>(false);
const deletingPlace = ref<boolean>(false);
const projectName = computed<string>(() => (project.value ? project.value.name : ''));
const internshipName = computed<string>(() => {
  const student = obj.value.Student?.User?.name;
  const place = obj.value.Place?.name;
  const discipline = obj.value.Discipline?.name;

  const name = [student, place].filter((part): part is string => Boolean(part)).join(' - ');
  return `${name || '-'}${discipline ? ` (${discipline})` : ''}`;
});
const internshipTimesheetForm = computed<CustomFormDefinition | null>(() => {
  const timesheet =
    education.value?.configuration.timesheets.find((timesheet) => {
      return timesheet.discipline_id == obj.value.discipline || timesheet.discipline_id === null;
    }) || null;

  return timesheet?.form || null;
});
const hasStarted = computed<boolean>(() => {
  if (!obj.value.start_date) return false;
  return new Date(obj.value.start_date) <= new Date();
});

const autoFiles = computed<AutoFile[]>(() => {
  return get_internship_auto_files(education.value as EducationTiny, obj.value, '__all__');
});

const hasCertificate = computed<boolean>(() => Boolean(education.value?.configuration.has_certificate));

const evaluationFormDefinition = ref<EvaluationFormDefinition | null>(null);

const defaultIntermediateEvaluations = computed(() => {
  // Get the default from the evaluation form definition
  return evaluationFormDefinition.value?.intermediate_evaluations ?? 0;
});

const evaluationLabel = computed(() => {
  const defaultCount = defaultIntermediateEvaluations.value;
  return `${t('form.internship.intermediate_evaluations.label')} (default: ${defaultCount})`;
});

function fetchEvaluationFormDefinition() {
  // NOTE: This makes an extra API call to fetch the internship detail just to get the evaluation form definition.
  // This is needed because the list endpoint doesn't include EvaluationForm to keep the payload small.
  // Future optimization: Add a lightweight property (e.g., `default_intermediate_evaluations`) to the
  // InternshipSerializer so we don't need this extra request.
  api.get(props.obj.self).then((response) => {
    const internship = response.data as Internship;
    if (internship.EvaluationForm) {
      evaluationFormDefinition.value = internship.EvaluationForm.definition;
    }
  });
}

onMounted(() => {
  fetchEvaluationFormDefinition();
});

const filteredPeriods = computed(() => {
  if (!project.value) return [];
  if (!obj.value.Student?.Track) return (project.value as Project).periods;

  return (project.value as Project).periods.filter((period) => {
    return (
      obj.value.Student?.block == period.ProgramInternship?.block &&
      obj.value.Student?.Track?.program_internships.includes(period.program_internship)
    );
  });
});

// Clean up config when intermediate_evaluations is explicitly cleared to null
watch(
  () => obj.value.config?.intermediate_evaluations,
  (newValue: number | null | undefined) => {
    if (newValue === null) {
      // Remove the key entirely when value is explicitly cleared
      if (obj.value.config && 'intermediate_evaluations' in obj.value.config) {
        delete obj.value.config.intermediate_evaluations;
      }
    }
  },
);

function save() {
  if (saving.value) return;

  saving.value = true;

  api
    .put(obj.value.self, {
      ...obj.value,
      student: obj.value.Student?.id,
      track: obj.value.Track?.id,
    })
    .then((res) => {
      obj.value.updated_at = res.data.updated_at;
      obj.value.updated_by = res.data.updated_by;
      store.updateObj('projectInternship', obj.value);
      notify.success(t('form.internship.saved'));
    })
    .catch((error) => {
      console.error('Error saving internship:', error);
    })
    .finally(() => {
      saving.value = false;
    });
}

function deletePlaceAssignment() {
  if (deletingPlace.value) return;

  confirm(t('form.internship.confirm_delete_place'), () => {
    deletingPlace.value = true;

    api
      .put(obj.value.self, {
        ...obj.value,
        project_place: null,
      })
      .then((res) => {
        obj.value.project_place = null;
        obj.value.ProjectPlace = undefined;
        obj.value.Place = undefined;
        obj.value.updated_at = res.data.updated_at;
        obj.value.updated_by = res.data.updated_by;
        store.updateObj('projectInternship', obj.value);
        notify.success(t('form.internship.place_removed'));
      })
      .catch((error) => {
        console.error('Error removing place assignment:', error);
        if (error.response?.data) {
          console.error('Server response:', error.response.data);
        }
        notify.error('Failed to unassign place. Please try again.');
      })
      .finally(() => {
        deletingPlace.value = false;
      });
  });
}

function updateObj(obj: Internship) {
  store.updateObj('projectInternship', obj);
}
</script>
