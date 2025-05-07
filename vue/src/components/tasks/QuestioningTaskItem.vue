<template>
  <task-item
    :icon="iconQuestioning"
    :title="definition.title?.[$lang] || 'Custom form'"
    :cta="definition.task_cta?.[$lang] || $t(`tasks.student.${questioning.type}.cta`)"
    :deadline="questioning.end_at"
    :completed="response !== undefined"
    @click="openForm"
  >
    <q-dialog v-if="questioning && responses" v-model="dialogVisible">
      <custom-form
        v-model="responses"
        :api-endpoint="student.rel_form_responses"
        :questioning="questioning"
      />
    </q-dialog>
  </task-item>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue';

import CustomForm from '@/components/custom_forms/CustomForm.vue';
import TaskItem from './TaskItem.vue';

import { iconQuestioning } from '@/icons';

const emit = defineEmits(['update:modelValue']);

const props = defineProps<{
  modelValue: CustomFormResponse[];
  student: Student;
  questioning: Questioning;
}>();

const dialogVisible = ref<boolean>(false);
const responses = ref<CustomFormResponse[]>(props.modelValue);
const response = ref<CustomFormResponse | undefined>(
  responses.value.find((response) => response.questioning === props.questioning.id) as CustomFormResponse | undefined,
);
const definition: CustomFormDefinition = props.questioning.form_definition as CustomFormDefinition;

function openForm(): void {
  dialogVisible.value = true;
}

watch(
  () => props.modelValue,
  (value) => {
    responses.value = value;
    response.value = value.find((response) => response.questioning === props.questioning.id) as
      | CustomFormResponse
      | undefined;
  },
);
</script>
