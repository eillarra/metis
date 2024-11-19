<template>
  <q-list v-if="questionings.length" bordered>
    <q-item-label header>{{ $t('questioning', 9) }}</q-item-label>
    <template v-for="questioning in questionings">
      <questioning-tops-task-item
        v-if="questioning.type == 'student_tops'"
        v-model="formDataResponses"
        :student="student"
        :questioning="questioning"
      />
    </template>
  </q-list>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';

import { api } from '@/axios';

import QuestioningTopsTaskItem from './QuestioningTopsTaskItem.vue';

const props = defineProps<{
  student: Student;
  questionings: Questioning[];
}>();

const dataLoaded = ref<boolean>(false);
const formDataResponses = ref<CustomFormResponse[]>([]);

onMounted(() => {
  api.get(props.student.rel_form_responses).then((res) => {
    formDataResponses.value = res.data;
    dataLoaded.value = true;
  });
});
</script>
