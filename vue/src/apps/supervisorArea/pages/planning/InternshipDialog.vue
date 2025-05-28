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
                <readonly-field :label="$t('field.email')" :value="((obj.Student as Student).User as User).email" />
                <readonly-field :label="$t('period')" :value="obj.Period?.full_name || '-'" />
                <readonly-field :label="$t('discipline')" :value="obj.Discipline?.name || '-'" />
                <div class="row q-col-gutter-x-lg q-pl-sm">
                  <readonly-field :label="$t('field.start_date')" :value="obj.start_date" class="col-12 col-md" />
                  <readonly-field :label="$t('field.end_date')" :value="obj.end_date" class="col-12 col-md" />
                </div>
              </div>
            </div>
          </div>
        </q-tab-panel>
        <q-tab-panel name="mentors">
          <mentors-view :obj="obj" @update:obj="(obj: Internship) => updateObj(obj)" />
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
            :type-options="[
              {
                value: null,
                label: 'Andere',
                visibility: [],
              },
              {
                value: 'afwezigheidattest',
                label: $t('form.file.type.afwezigheidattest'),
                visibility: ['student'],
                date_select: true,
              },
              { value: 'risicoanalyse', label: $t('form.file.type.risicoanalyse'), visibility: ['place', 'student'] },
            ]"
            :visibility-options="['place', 'student']"
            :auto-files="autoFiles"
          />
        </q-tab-panel>
      </q-tab-panels>
    </template>
  </full-dialog>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { notify } from '@/notify';
import { get_internship_auto_files } from '@/utils/files.js';

import { useStore } from '../../store.js';

import BreaksList from '@/apps/educationOffice/components/BreaksList.vue';
import FullDialog from '@/components/FullDialog.vue';
import PlaceBox from '@/components/PlaceBox.vue';
import DateSelect from '@/components/forms/DateSelect.vue';
import DisciplineSelect from '@/components/forms/DisciplineSelect.vue';
import ReadonlyField from '@/components/forms/ReadonlyField.vue';
import FilesView from '@/components/rel/FilesView.vue';
import EvaluationsView from '@/components/stages/EvaluationsView.vue';
import MentorsView from '@/components/stages/MentorsView.vue';
import TimesheetsView from '@/components/stages/TimesheetsView.vue';

import {
  iconActions,
  iconEvaluations,
  iconFiles,
  iconInfo,
  iconInternship,
  iconMentors,
  iconProgram,
  iconTimesheet,
} from '@/icons';

defineEmits(['delete:obj']);

const props = defineProps<{
  obj: Internship;
}>();

const { t } = useI18n();
const store = useStore();
const { education, project } = storeToRefs(store);

const obj = ref<Internship>(props.obj);
const tab = ref<string>('info');
const projectName = computed<string>(() => (project.value ? project.value.name : ''));
const internshipName = computed<string>(
  () => `${obj.value.Student?.User?.name} - ${obj.value.Place?.name || ''} (${obj.value.Discipline?.name})`,
);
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

function save() {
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
    });
}

function updateObj(obj: Internship) {
  store.updateObj('projectInternship', obj);
}
</script>
