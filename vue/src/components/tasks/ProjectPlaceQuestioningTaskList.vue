<template>
  <q-list v-if="questionings.length" bordered>
    <q-item-label header>{{ $t('questioning', 9) }}</q-item-label>
    <template v-for="questioning in questionings" :key="questioning.id">
      <questioning-info-sheet
        v-if="questioning.type == 'project_place_information'"
        :responses="responses"
        :questioning="questioning"
      />
      <project-place-questioning-task-item
        v-else
        v-model="responses"
        :project="project"
        :project-place="projectPlace"
        :questioning="questioning"
      />
    </template>
  </q-list>
</template>

<script setup lang="ts">
import QuestioningInfoSheet from './QuestioningInfoSheet.vue';
import ProjectPlaceQuestioningTaskItem from './ProjectPlaceQuestioningTaskItem.vue';

defineProps<{
  project: Project;
  projectPlace: ProjectPlaceTiny;
  questionings: Questioning[];
}>();

const responses = defineModel<CustomFormResponse[]>({ required: true });
</script>
