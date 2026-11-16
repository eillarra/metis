<template>
  <div>
    <custom-form-viewer v-if="form" :form-definition="form" :form-data="data" />
    <p v-if="form" class="text-caption text-grey-7 q-mt-md q-mb-none">{{ $t(noteKey) }}</p>
    <no-results v-else />
  </div>
</template>

<script setup lang="ts">
/**
 * Read-only view of an info sheet, for the education office.
 *
 * The office shows the sheet of a place or a student but does not store it: `info_sheet`
 * is read-only on the serializers, so an editable form here would silently drop every
 * change. Only the place-office page (place) and the student area (student) save it.
 */
import { computed } from 'vue';

import CustomFormViewer from '@/components/custom_forms/CustomFormViewer.vue';
import NoResults from '@/components/NoResults.vue';

const props = withDefaults(
  defineProps<{
    data: CustomFormData;
    form: CustomFormDefinition | null;
    subject?: 'place' | 'student';
  }>(),
  { subject: 'place' },
);

const noteKey = computed<string>(() =>
  props.subject === 'student' ? 'info_sheet_readonly_student' : 'info_sheet_readonly',
);
</script>
