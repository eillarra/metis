<template>
  <task-item
    :icon="iconQuestioning"
    :title="definition.title?.[$lang] || 'Custom form'"
    :cta="definition.task_cta?.[$lang] || $t(`tasks.place.${questioning.type}.cta`)"
    :deadline="questioning.end_at"
    :completed="response !== undefined"
    @click="openForm"
  >
    <q-dialog v-if="questioning && responses" v-model="dialogVisible">
      <custom-form
        v-if="questioning.type == 'custom_form' || questioning.type == 'project_place_information'"
        v-model="responses"
        :api-endpoint="projectPlace.rel_form_responses"
        :questioning="questioning"
        :subtitle="projectPlace.Place?.name"
      />
      <project-place-availability-form v-else :project="project" />
    </q-dialog>
  </task-item>
</template>

<script setup lang="ts">
import { ref, watch, computed } from 'vue';

import CustomForm from '@/components/custom_forms/CustomForm.vue';
import ProjectPlaceAvailabilityForm from '@/components/custom_forms/ProjectPlaceAvailabilityForm.vue';
import TaskItem from './TaskItem.vue';

import { iconQuestioning } from '@/icons';

const emit = defineEmits(['update:modelValue']);

const props = defineProps<{
  modelValue: CustomFormResponse[];
  project: Project;
  projectPlace: ProjectPlaceTiny;
  questioning: Questioning;
}>();

const responses = ref<CustomFormResponse[]>([]);
const dialogVisible = ref<boolean>(false);

const definition = computed(() => props.questioning.form_definition);

const response = computed(() =>
  props.modelValue.find((response: CustomFormResponse) => response.questioning === props.questioning.id),
);

function openForm() {
  responses.value = props.modelValue;
  dialogVisible.value = true;
}

watch(
  () => responses.value,
  (newResponses) => {
    emit('update:modelValue', newResponses);
  },
  { deep: true },
);
</script>
