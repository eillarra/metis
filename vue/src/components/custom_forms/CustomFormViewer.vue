<template>
  <div class="custom-form-viewer">
    <!-- Form header with metadata -->
    <div v-if="submittedAt || submittedBy" class="form-metadata q-mb-lg q-pa-md bg-grey-1 rounded-borders">
      <div class="row q-col-gutter-md">
        <div v-if="submittedBy" class="col-12 col-md-6">
          <div class="text-caption text-grey-7">{{ $t('form.submitted_by') }}</div>
          <div class="text-body2 text-weight-medium">{{ submittedBy.name }}</div>
          <div v-if="submittedBy.email" class="text-caption text-grey-6">{{ submittedBy.email }}</div>
        </div>
        <div v-if="submittedAt" class="col-12 col-md-6">
          <div class="text-caption text-grey-7">{{ $t('form.submitted_at') }}</div>
          <div class="text-body2">{{ formatDate(submittedAt) }}</div>
        </div>
      </div>
    </div>

    <!-- Form description -->
    <marked-div v-if="formDescription" :text="formDescription" class="q-mb-lg form-description" />

    <!-- Form content -->
    <div v-for="(fieldset, idx) in visibleFieldsets" :key="idx" class="fieldset q-mb-xl">
      <h5 v-if="fieldset.legend" class="fieldset-legend text-h6 text-weight-regular q-mb-md q-mt-none">
        {{ getTextValue(fieldset.legend) }}
      </h5>

      <div v-if="fieldset.description" class="fieldset-description q-mb-md">
        <marked-div :text="getTextValue(fieldset.description)" />
      </div>

      <div class="fieldset-fields q-gutter-y-md">
        <custom-form-field-viewer
          v-for="field in fieldset.fields"
          :key="field.code || field.component"
          :field="field"
          :value="formData[field.code]"
        />
      </div>
    </div>

    <!-- Empty state -->
    <div v-if="!visibleFieldsets.length" class="text-center q-py-xl">
      <q-icon name="description" size="48px" class="text-grey-4 q-mb-md" />
      <div class="text-h6 text-grey-6">{{ $t('form.no_content') }}</div>
      <div class="text-body2 text-grey-5">{{ $t('form.no_content_description') }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { cloneDeep } from 'lodash';

import MarkedDiv from '../MarkedDiv.vue';
import CustomFormFieldViewer from './CustomFormFieldViewer.vue';
import { formatDate } from '@/utils/dates';

const { locale } = useI18n();

const props = defineProps<{
  formDefinition: CustomFormDefinition;
  formData: CustomFormData;
  submittedAt?: string;
  submittedBy?: { name: string; email?: string };
  showMetadata?: boolean;
  projectPlaceOptions?: ProjectPlaceOption[];
  skipPlaceIds?: number[];
}>();

const formDescription = computed<string | null>(() => {
  if (props.formDefinition.description) {
    return getTextValue(props.formDefinition.description);
  }
  return null;
});

const visibleFieldsets = computed(() => {
  return translatedFormDefinition.value.fieldsets.filter(fieldsetIsVisible);
});

const translatedFormDefinition = computed<CustomFormDefinition>(() => {
  const formDefinition = cloneDeep(props.formDefinition);

  formDefinition.fieldsets.forEach((fieldset) => {
    fieldset.fields.forEach((field) => {
      if (['select', 'option_group', 'option_grid'].includes(field.type) && field.options) {
        field.options = (field.options as FieldOption[]).map((option) => {
          return {
            ...option,
            label: locale.value === 'en' ? option.label.en : option.label.nl,
          };
        }) as TranslatedFieldOption[];
      }
      if (field.type === 'option_grid' && field.rows) {
        field.rows = (field.rows as FieldOption[]).map((row) => {
          return {
            ...row,
            label: locale.value === 'en' ? row.label.en : row.label.nl,
          };
        }) as TranslatedFieldOption[];
      }
      if (field.type === 'timetable' && field.days) {
        field.days = (field.days as FieldOption[]).map((day) => {
          return {
            ...day,
            label: locale.value === 'en' ? day.label.en : day.label.nl,
          };
        }) as TranslatedFieldOption[];
      }
      if (field.type === 'timetable' && field.time_slots) {
        field.time_slots = (field.time_slots as FieldOption[]).map((slot) => {
          return {
            ...slot,
            label: locale.value === 'en' ? slot.label.en : slot.label.nl,
          };
        }) as TranslatedFieldOption[];
      }
    });
  });

  return formDefinition;
});

function getTextValue(translation: Translation): string {
  if (typeof translation === 'string') return translation;
  return translation[locale.value as 'en' | 'nl'] || translation.nl;
}

function fieldsetIsVisible(_fieldset: Fieldset): boolean {
  // Note: Rule-based visibility not implemented in current type definition
  // if (fieldset.rule) {
  //   if (fieldset.rule.type === 'equals') {
  //     return props.formData[fieldset.rule.field] === fieldset.rule.value;
  //   }
  // }
  return true;
}
</script>

<style scoped>
.custom-form-viewer {
  max-width: 800px;
}

.form-metadata {
  border-left: 4px solid #1976d2;
}

.form-description {
  padding: 16px;
  background-color: #f8f9fa;
  border-radius: 8px;
  border-left: 4px solid #17a2b8;
}

.fieldset {
  border: 1px solid #e9ecef;
  border-radius: 8px;
  padding: 20px;
  background-color: #ffffff;
}

.fieldset-legend {
  color: #495057;
  border-bottom: 2px solid #e9ecef;
  padding-bottom: 8px;
}

.fieldset-description {
  padding: 12px;
  background-color: #f8f9fa;
  border-radius: 4px;
  border-left: 3px solid #6c757d;
}

.fieldset-fields {
  margin-top: 16px;
}

/* Responsive adjustments */
@media (max-width: 600px) {
  .fieldset {
    padding: 16px;
  }

  .custom-form-viewer {
    max-width: 100%;
  }
}
</style>
