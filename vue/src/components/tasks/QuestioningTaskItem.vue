<template>
  <task-item
    :icon="isTopsForm ? iconTops : iconQuestioning"
    :title="formTitle"
    :cta="taskCta || $t(`tasks.student.${questioning.type}.cta`)"
    :deadline="questioning.end_at"
    :completed="response !== undefined"
    @click="openForm"
  >
    <q-dialog v-if="questioning && responses" v-model="dialogVisible">
      <tops-form
        v-if="isTopsForm"
        v-model="responses"
        :api-endpoint="student.rel_form_responses"
        :questioning="questioning"
        :project-places="projectPlaces"
        :skip-place-ids="skipPlaceIds"
        :skip-discipline-ids="skipDisciplineIds"
      />
      <custom-form v-else v-model="responses" :api-endpoint="student.rel_form_responses" :questioning="questioning" />
    </q-dialog>
  </task-item>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { usePage } from '@inertiajs/vue3';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { useFormDefinition } from '@/composables/questionings';

import CustomForm from '@/components/custom_forms/CustomForm.vue';
import TopsForm from '@/components/custom_forms/TopsForm.vue';
import TaskItem from './TaskItem.vue';

import { iconQuestioning, iconTops } from '@/icons';

const { locale } = useI18n();

const emit = defineEmits(['update:modelValue']);

const props = defineProps<{
  modelValue: CustomFormResponse[];
  student: Student;
  questioning: Questioning;
  skipDisciplineIds?: number[];
}>();

const page = usePage();

const isTopsForm = computed(() => props.questioning.type === 'student_tops');
const projectPlaces = ref<ProjectPlace[]>([]);
const skipPlaceIds = computed<number[]>(() => (page.props.skip_place_ids as number[]) || []);
const skipDisciplineIds = computed<number[]>(
  () => props.skipDisciplineIds || (page.props.discipline_ids as number[]) || [],
);

const dialogVisible = ref<boolean>(false);
const responses = ref<CustomFormResponse[]>(props.modelValue);
const response = ref<CustomFormResponse | undefined>(
  responses.value.find((response) => response.questioning === props.questioning.id) as CustomFormResponse | undefined,
);

// Use composable for translated form fields
const definition = computed(() => props.questioning.form_definition as CustomFormDefinition | TopsFormDefinition);
const { formTitle, taskCta } = useFormDefinition(definition, locale);

function openForm(): void {
  dialogVisible.value = true;
  if (isTopsForm.value && !projectPlaces.value.length) {
    fetchProjectPlaces();
  }
}

async function fetchProjectPlaces(): Promise<void> {
  const res = await api.get(props.questioning.self + 'options/');
  projectPlaces.value = res.data;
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
