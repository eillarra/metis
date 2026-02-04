<template>
  <q-list v-if="questionings.length" bordered>
    <q-item-label header>{{ $t('questioning', 9) }}</q-item-label>
    <template v-for="questioning in questionings">
      <questioning-info-sheet
        v-if="questioning.type == 'student_information'"
        :responses="props.responses"
        :questioning="questioning"
      />
      <questioning-task-item v-else v-model="props.responses" :student="student" :questioning="questioning" />
    </template>
  </q-list>
</template>

<script setup lang="ts">
import QuestioningInfoSheet from './QuestioningInfoSheet.vue';
import QuestioningTaskItem from './QuestioningTaskItem.vue';

const props = defineProps<{
  student: Student;
  questionings: Questioning[];
  responses: CustomFormResponse[];
}>();
</script>
