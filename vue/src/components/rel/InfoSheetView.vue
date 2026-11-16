<template>
  <div>
    <template v-if="form">
      <custom-form-viewer :form-definition="form" :form-data="data" />
      <p class="text-caption text-grey-7 q-mt-md q-mb-none">{{ $t(noteKey) }}</p>
    </template>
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

type InfoSheetVariant = 'office-place' | 'office-student' | 'student-place';

const NOTE_KEYS: Record<InfoSheetVariant, string> = {
  'office-place': 'info_sheet_readonly',
  'office-student': 'info_sheet_readonly_student',
  'student-place': 'info_sheet_readonly_place_for_student',
};

const props = withDefaults(
  defineProps<{
    data: CustomFormData;
    form: CustomFormDefinition | null;
    variant?: InfoSheetVariant;
  }>(),
  { variant: 'office-place' },
);

const noteKey = computed<string>(() => NOTE_KEYS[props.variant]);
</script>
