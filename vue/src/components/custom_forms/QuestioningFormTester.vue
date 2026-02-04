<template>
  <tops-form
    v-if="questioning.type === 'student_tops'"
    :questioning="questioning"
    :model-value="[]"
    :api-endpoint="''"
    :project-places="projectPlaces"
    :skip-place-ids="[]"
    :skip-discipline-ids="[]"
    :preview-lang="previewLang"
    preview
  />
  <custom-form
    v-else-if="isCustomInformationForm && questioning.form_definition && 'fieldsets' in questioning.form_definition"
    :questioning="questioning"
    :model-value="[]"
    :api-endpoint="''"
    :preview-lang="previewLang"
    preview
  />
  <div v-else class="text-center q-py-lg">
    <q-icon name="help_outline" size="48px" class="text-grey-4 q-mb-md" />
    <div class="text-h6 text-grey-6">Preview Not Available</div>
    <div class="text-body2 text-grey-5">Preview is not supported for questioning type: {{ questioning.type }}</div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';

import { api } from '@/axios';
import TopsForm from './TopsForm.vue';
import CustomForm from './CustomForm.vue';

const props = defineProps<{
  questioning: Questioning;
  previewLang?: string;
}>();

const projectPlaces = ref<ProjectPlace[]>([]);

const isCustomInformationForm = computed(() => {
  return ['student_information', 'project_place_information', 'project_place_availability', 'custom_form'].includes(
    props.questioning.type,
  );
});

async function fetchProjectPlaceOptions(): Promise<void> {
  if (props.questioning.type === 'student_tops') {
    try {
      const response = await api.get(`${props.questioning.self}options/`);
      projectPlaces.value = response.data || [];
    } catch (error) {
      console.warn('Failed to fetch project place options for preview:', error);
      projectPlaces.value = [];
    }
  }
}

onMounted(() => {
  fetchProjectPlaceOptions();
});
</script>

<style scoped>
/* No styles needed - component renders form components directly */
</style>
