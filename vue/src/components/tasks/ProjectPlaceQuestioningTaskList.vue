<template>
  <q-list v-if="questionings.length" bordered>
    <q-item-label header>{{ $t('questioning', 9) }}</q-item-label>
    <template v-for="questioning in questionings">
      <questioning-info-sheet
        v-if="questioning.type == 'project_place_information'"
        :responses="props.responses"
        :questioning="questioning"
      />
      <project-place-questioning-task-item
        v-else
        v-model="props.responses"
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

const props = defineProps<{
  project: Project;
  projectPlace: ProjectPlaceTiny;
  questionings: Questioning[];
  responses: CustomFormResponse[];
}>();
</script>
