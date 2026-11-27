<template>
  <div v-if="student">
    <div class="row q-col-gutter-sm q-mb-lg">
      <h3 class="text-ugent col-12 col-md-3 q-mb-none">{{ $t('my_tasks') }}</h3>
      <div class="col"></div>
    </div>
    <div v-if="initializing" class="flex justify-center q-pa-xl" role="status" aria-live="polite">
      <q-spinner color="ugent" size="48px" />
    </div>
    <template v-else>
      <div v-if="initFailed" class="text-center q-mb-lg" role="alert">
        <div class="text-h6 q-mb-md">{{ $t('tasks.load_failed') }}</div>
        <q-btn unelevated color="ugent" :label="$t('tasks.retry')" @click="retry" />
      </div>
      <div v-if="allSigned === false">
        <signature-task-list class="q-mb-lg" />
        Je wenst in het academiejaar {{ project?.name }} je {{ student?.Block?.name }}-stage <strong>niet</strong> op te
        nemen.<br />Breng de stagecel hiervan op de hoogte door te mailen naar
        <a :href="`mailto:${education?.office_email}`" target="_blank">{{ education?.office_email }}</a>.
      </div>
      <no-tasks v-else-if="!initFailed && !activeQuestionings.length" />
      <div v-else-if="!responsesFailed && activeQuestionings.length">
        <questioning-task-list
          v-if="activeQuestionings"
          :student="student"
          :questionings="activeQuestionings"
          v-model="formResponses"
        />
      </div>
    </template>
  </div>
  <div v-else class="text-center q-my-xl">
    <div v-if="initializing" class="flex justify-center q-pa-xl" role="status" aria-live="polite">
      <q-spinner color="ugent" size="48px" />
    </div>
    <div v-else role="alert">{{ $t('tasks.load_failed') }}</div>
  </div>
</template>

<script setup lang="ts">
import { storeToRefs } from 'pinia';

import { useStore } from '../../store';

import QuestioningTaskList from '@/components/tasks/QuestioningTaskList.vue';
import NoTasks from '@/components/tasks/NoTasks.vue';
import SignatureTaskList from '../../components/SignatureTaskList.vue';

const store = useStore();

const {
  education,
  project,
  student,
  allSigned,
  activeQuestionings,
  formResponses,
  initializing,
  initFailed,
  responsesFailed,
} = storeToRefs(store);

function retry() {
  store.init();
}
</script>
