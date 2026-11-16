<style scoped>
.form-view__text {
  white-space: pre-line;
}
</style>

<template>
  <div>
    <marked-div v-if="formDescription" :text="formDescription" class="q-mb-xl" />
    <div v-for="(section, sectionIndex) in sections" :key="`section-${sectionIndex}`" class="q-mb-lg">
      <h5 v-if="section.legend" class="text-body1 text-weight-regular q-mt-none q-mb-sm">{{ section.legend }}</h5>
      <p v-if="section.description" class="text-caption text-grey-7 q-mb-sm">{{ section.description }}</p>

      <div v-for="(field, fieldIndex) in section.fields" :key="`field-${sectionIndex}-${fieldIndex}`" class="q-mb-md">
        <div class="text-body2 text-weight-medium text-grey-9 q-mb-xs">{{ field.label }}</div>

        <q-markup-table
          v-if="field.kind === 'grid'"
          flat
          dense
          class="ugent__data-table dense q-mt-xs"
          data-test="form-view-grid"
        >
          <thead class="text-left">
            <tr>
              <th></th>
              <th v-for="(column, columnIndex) in field.columns" :key="columnIndex" class="text-center">
                {{ column }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, rowIndex) in field.rows" :key="rowIndex">
              <td>{{ row.label }}</td>
              <td v-for="(selected, cellIndex) in row.cells" :key="cellIndex" class="text-center">
                <q-icon v-if="selected" :name="iconCheck" size="xs" color="ugent" />
              </td>
            </tr>
          </tbody>
        </q-markup-table>

        <q-markup-table
          v-else-if="field.kind === 'table'"
          flat
          dense
          class="ugent__data-table dense q-mt-xs"
          data-test="form-view-table"
        >
          <thead class="text-left">
            <tr>
              <th v-for="(column, columnIndex) in field.columns" :key="columnIndex">{{ column }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, rowIndex) in field.tableRows" :key="rowIndex">
              <td v-for="(cell, cellIndex) in row" :key="cellIndex">{{ cell }}</td>
            </tr>
          </tbody>
        </q-markup-table>

        <p v-else class="form-view__text q-mb-none" :class="{ 'text-grey-6': !field.text }">
          {{ field.text || '-' }}
        </p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * Shows a filled-in custom form as labelled values, without any input.
 *
 * Use it where the data can only be read, so no form is shown that cannot be saved.
 */
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';

import { useFormDefinition } from '@/composables/questionings';

import MarkedDiv from '@/components/MarkedDiv.vue';

import { buildFormView } from '@/utils/formView';

import { iconCheck } from '@/icons';

const props = defineProps<{
  formDefinition: CustomFormDefinition;
  formData: CustomFormData;
}>();

const { locale } = useI18n();

const definition = computed(() => props.formDefinition);
const { formDescription } = useFormDefinition(definition, locale);

const sections = computed(() =>
  buildFormView(props.formDefinition, props.formData, locale.value === 'en' ? 'en' : 'nl'),
);
</script>
