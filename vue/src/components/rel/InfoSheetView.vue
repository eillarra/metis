<template>
  <div>
    <custom-form-viewer v-if="form" :form-definition="form" :form-data="data" />
    <p v-if="form" class="text-caption text-grey-7 q-mt-md q-mb-none">{{ $t(noteKey) }}</p>
    <no-results v-else />
  </div>
</template>

<script setup lang="ts">
/**
 * Read-only view of an info sheet.
 *
 * `info_sheet` is read-only on the serializers, so an editable form here would silently
 * drop every change. The sheet is saved elsewhere: the place office saves the place
 * sheet, the student area saves the student sheet.
 */
import { computed } from 'vue';

import CustomFormViewer from '@/components/custom_forms/CustomFormViewer.vue';
import NoResults from '@/components/NoResults.vue';

const props = withDefaults(
  defineProps<{
    data: CustomFormData;
    form: CustomFormDefinition | null;
    subject?: 'place' | 'student';
    audience?: 'office' | 'student';
  }>(),
  { subject: 'place', audience: 'office' },
);

const noteKey = computed<string>(() => {
  if (props.audience === 'student') {
    return props.subject === 'place' ? 'info_sheet_readonly_place_for_student' : 'info_sheet_readonly_student';
  }

  return props.subject === 'student' ? 'info_sheet_readonly_student' : 'info_sheet_readonly';
});
</script>
