<template>
  <task-item
    :icon="iconInfoSheet"
    :title="questioning.form_definition.title?.[$lang] || 'Infofiche'"
    :cta="questioning.form_definition.task_cta?.[$lang] || $t(`tasks.student.${questioning.type}.cta`)"
    :deadline="questioning.end_at"
    :completed="response !== undefined"
    @click="openInfoSheet"
  />
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';

import TaskItem from './TaskItem.vue';

import { iconInfoSheet } from '@/icons';

const props = defineProps<{
  responses: CustomFormResponse[];
  questioning: Questioning;
}>();

const router = useRouter();

const response = ref<TopsFormResponse | undefined>(
  props.responses.find((response) => response.questioning === props.questioning.id) as TopsFormResponse | undefined,
);

function openInfoSheet() {
  router.push({
    name: 'infoSheet',
  });
}
</script>
