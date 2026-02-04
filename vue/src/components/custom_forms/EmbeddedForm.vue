<style scoped></style>

<template>
  <custom-form-fields
    v-model="mutable"
    :definition="formDefinition"
    :description="formDescription"
    :disable="disable"
    @update:is-valid="$emit('update:isValid', $event)"
    @update:pending-fields="$emit('update:pendingFields', $event)"
  />
</template>

<script setup lang="ts">
/**
 * Embedded form component for inline form editing.
 *
 * Thin wrapper around CustomFormFields that provides v-model binding
 * and exposes validation state. Use for embedding forms directly in pages
 * (e.g., InfoSheetPage, TimesheetsForm) without a dialog wrapper.
 *
 * For dialog-based forms, use CustomForm.vue instead.
 */
import { computed, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';

import { useFormDefinition } from '@/composables/questionings';
import CustomFormFields from './CustomFormFields.vue';

const { locale } = useI18n();

const props = withDefaults(
  defineProps<{
    formDefinition: CustomFormDefinition;
    modelValue: CustomFormData;
    disable?: boolean;
  }>(),
  {
    disable: false,
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: CustomFormData];
  'update:isValid': [value: boolean];
  'update:pendingFields': [value: string[]];
}>();

const definition = computed(() => props.formDefinition);
const { formDescription } = useFormDefinition(definition, locale);

const mutable = ref<CustomFormData>(props.modelValue || {});

watch(
  () => props.modelValue,
  (value) => {
    mutable.value = value || {};
  },
);

watch(
  mutable,
  (value) => {
    emit('update:modelValue', value);
  },
  { deep: true },
);
</script>
