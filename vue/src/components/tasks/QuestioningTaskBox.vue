<template>
  <q-list v-if="questionings.length" bordered>
    <q-item-label v-if="showHeader" header>{{ $t('questioning', 9) }}</q-item-label>
    <template v-for="questioning in questionings" :key="questioning.id">
      <task-item
        :title="(questioning.form_definition.title as any)?.[displayLang] || 'Custom form'"
        :cta="getCtaForQuestioning(questioning)"
        :deadline="questioning.end_at"
        :completed="isCompleted(questioning.id)"
        :icon="questioning.type === 'project_place_information' ? iconInfoSheet : iconQuestioning"
        @click="openForm(questioning)"
      />
    </template>

    <q-dialog v-if="selectedQuestioning && !previewMode" v-model="dialogVisible">
      <custom-form
        v-if="selectedQuestioning.type === 'custom_form'"
        v-model="responses"
        :api-endpoint="projectPlace?.rel_form_responses || ''"
        :questioning="selectedQuestioning"
        :subtitle="projectPlace?.Place?.name"
      />
      <project-place-availability-form v-else-if="project" :project="project" />
    </q-dialog>

    <q-dialog v-if="selectedQuestioning && previewMode" v-model="dialogVisible">
      <questioning-form-tester :questioning="selectedQuestioning" :preview-lang="previewLang" />
    </q-dialog>
  </q-list>
</template>

<script setup lang="ts">
import { ref, computed, getCurrentInstance } from 'vue';
import { useRouter } from 'vue-router';
import TaskItem from './TaskItem.vue';
import CustomForm from '@/components/custom_forms/CustomForm.vue';
import ProjectPlaceAvailabilityForm from '@/components/custom_forms/ProjectPlaceAvailabilityForm.vue';
import QuestioningFormTester from '@/components/custom_forms/QuestioningFormTester.vue';
import { iconInfoSheet, iconQuestioning } from '@/icons';

const instance = getCurrentInstance();
const $lang = instance?.appContext.config.globalProperties.$lang;
const router = useRouter();

const props = withDefaults(
  defineProps<{
    project?: Project;
    projectPlace?: ProjectPlaceTiny;
    questionings: Questioning[];
    responses?: CustomFormResponse[];
    previewMode?: boolean;
    showHeader?: boolean;
    previewLang?: string;
  }>(),
  {
    responses: () => [],
    previewMode: false,
    showHeader: true,
  },
);

const responses = defineModel<CustomFormResponse[]>({ required: false });

const selectedQuestioning = ref<Questioning>();
const dialogVisible = ref<boolean>(false);

// Use preview language if provided, otherwise fall back to global $lang
const displayLang = computed(() => props.previewLang || $lang || 'nl');

const responsesByQuestioning = computed<Record<number, CustomFormResponse>>(() => {
  const map: Record<number, CustomFormResponse> = {};
  (responses?.value || props.responses || []).forEach((response: CustomFormResponse) => {
    map[response.questioning] = response;
  });
  return map;
});

function isCompleted(questioningId: number): boolean {
  return questioningId in responsesByQuestioning.value;
}

function getCtaForQuestioning(questioning: Questioning): string | undefined {
  const customCta = (questioning.form_definition.task_cta as any)?.[displayLang.value];
  if (customCta && customCta.trim()) {
    return customCta;
  }
  // If no custom CTA is defined, return undefined to hide the CTA
  return undefined;
}

function openForm(questioning: Questioning): void {
  if (!props.previewMode && questioning.type === 'project_place_information') {
    router.push({ name: 'infoSheet' });
    return;
  }

  selectedQuestioning.value = questioning;
  dialogVisible.value = true;
}
</script>
