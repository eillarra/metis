<template>
  <div v-if="activeQuestionings">
    {{ $t('tasks.intro', { email: education.office_email }) }}
    <div class="q-gutter-y-sm q-mt-md">
      <q-banner
        v-for="questioning in activeQuestionings"
        :key="questioning.id"
        :inline-actions="$q.screen.gt.sm"
        class="bg-yellow-3"
      >
        <template #default>
          <div class="text-body1 q-py-xs">
            <span v-if="questioning.form_definition.task_cta">{{ questioning.form_definition.task_cta[$lang] }}</span>
            <span v-else>{{ $t(`tasks.place.${questioning.type}.text`, { project_name: project.name }) }}</span
            ><br />
            <em>Deadline: {{ formatDate(questioning.end_at) }}</em>
          </div>
        </template>
        <template #action>
          <q-spinner v-if="!dataLoaded" color="yellow" size="2em" />
          <q-btn
            v-else
            @click="openQuestioning(questioning)"
            outline
            square
            color="ugent"
            :label="questioning.id in questioningsWithResponse ? $t(`form.update`) : $t(`form.fill_in`)"
          />
        </template>
      </q-banner>
    </div>
    <q-dialog v-if="selectedQuestioning && formDataResponses" v-model="dialogForm">
      <custom-form
        v-if="selectedQuestioning.type == 'custom_form' || selectedQuestioning.type == 'project_place_information'"
        v-model="formDataResponses"
        :api-endpoint="projectPlace.rel_form_responses"
        :questioning="selectedQuestioning"
        :subtitle="projectPlace.Place?.name"
      />
      <project-place-availability-form v-else :project="project" />
    </q-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, computed } from 'vue';

import { api } from '@/axios';
import { formatDate } from '@/utils/dates';

import ProjectPlaceAvailabilityForm from '@/components/custom_forms/ProjectPlaceAvailabilityForm.vue';
import CustomForm from '@/components/custom_forms/CustomForm.vue';

const props = defineProps<{
  education: EducationTiny;
  project: Project;
  projectPlace: ProjectPlaceTiny;
  activeQuestionings: Questioning[];
}>();

const dataLoaded = ref<boolean>(false);
const dialogForm = ref<boolean>(false);

const selectedQuestioning = ref<Questioning>();
const formDataResponses = ref<CustomFormResponse[]>();

const questioningsWithResponse = computed<Set<number>>(() => {
  const ids = new Set<number>();
  formDataResponses.value?.forEach((response: CustomFormResponse) => {
    ids.add(response.questioning);
  });
  return ids;
});

function openQuestioning(questioning: Questioning) {
  selectedQuestioning.value = questioning;
  dialogForm.value = true;
}

onMounted(() => {
  api.get(props.projectPlace.rel_form_responses).then((response) => {
    formDataResponses.value = response.data;
    dataLoaded.value = true;
  });
});
</script>
