<template>
  <div class="custom-form-field-viewer">
    <div class="field-label q-mb-sm">
      <span class="text-body1 text-weight-medium">{{ getTextValue(field.label) }}</span>
      <q-badge v-if="field.required" color="orange" class="q-ml-sm">
        {{ $t('form.required') }}
      </q-badge>
    </div>

    <div class="field-value">
      <!-- Input fields (text, number, email, etc.) -->
      <div v-if="isInputField(field)" class="text-body2">
        <span v-if="value" class="field-value-content">{{ formatInputValue(value, field.type) }}</span>
        <span v-else class="text-grey-6 italic">{{ $t('form.no_response') }}</span>
      </div>

      <!-- Select fields -->
      <div v-else-if="field.type === 'select'" class="text-body2">
        <div v-if="field.multiple && Array.isArray(value) && value.length">
          <q-chip
            v-for="item in value"
            :key="item"
            :label="getOptionLabel(field.options, item)"
            dense
            color="blue-1"
            text-color="blue-8"
            class="q-mr-xs q-mb-xs"
          />
        </div>
        <span v-else-if="!field.multiple && value" class="field-value-content">
          {{ getOptionLabel(field.options, value) }}
        </span>
        <span v-else class="text-grey-6 italic">{{ $t('form.no_response') }}</span>
      </div>

      <!-- Option group (radio/checkbox) -->
      <div v-else-if="field.type === 'option_group'" class="text-body2">
        <div v-if="field.multiple && Array.isArray(value) && value.length">
          <q-chip
            v-for="item in value"
            :key="item"
            :label="getOptionLabel(field.options, item)"
            dense
            color="green-1"
            text-color="green-8"
            class="q-mr-xs q-mb-xs"
          />
        </div>
        <span v-else-if="!field.multiple && value" class="field-value-content">
          {{ getOptionLabel(field.options, value) }}
        </span>
        <span v-else class="text-grey-6 italic">{{ $t('form.no_response') }}</span>
      </div>

      <!-- Option grid -->
      <div v-else-if="field.type === 'option_grid'" class="text-body2">
        <q-markup-table v-if="value && Object.keys(value).length" dense flat bordered>
          <thead>
            <tr>
              <th class="text-left">{{ $t('form.option') }}</th>
              <th class="text-left">{{ $t('form.selection') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in field.rows" :key="row.value">
              <td class="text-weight-medium">{{ getTextValue(row.label) }}</td>
              <td>
                <span v-if="field.multiple && Array.isArray(value[row.value])">
                  <q-chip
                    v-for="item in value[row.value]"
                    :key="item"
                    :label="getOptionLabel(field.options, item)"
                    dense
                    color="purple-1"
                    text-color="purple-8"
                    class="q-mr-xs"
                  />
                </span>
                <span v-else-if="!field.multiple && value[row.value]">
                  {{ getOptionLabel(field.options, value[row.value]) }}
                </span>
                <span v-else class="text-grey-6 italic">{{ $t('form.no_selection') }}</span>
              </td>
            </tr>
          </tbody>
        </q-markup-table>
        <span v-else class="text-grey-6 italic">{{ $t('form.no_response') }}</span>
      </div>

      <!-- Timetable field -->
      <div v-else-if="field.type === 'timetable'" class="text-body2">
        <q-markup-table v-if="value && Object.keys(value).length" dense flat bordered>
          <thead>
            <tr>
              <th class="text-left">{{ $t('form.day') }}</th>
              <th class="text-left">{{ $t('form.time_slots') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="day in field.days" :key="day.value">
              <td class="text-weight-medium">{{ getTextValue(day.label) }}</td>
              <td>
                <span v-if="value[day.value] && value[day.value].length">
                  <q-chip
                    v-for="slot in value[day.value]"
                    :key="slot"
                    :label="getOptionLabel(field.time_slots, slot)"
                    dense
                    color="amber-1"
                    text-color="amber-8"
                    class="q-mr-xs"
                  />
                </span>
                <span v-else class="text-grey-6 italic">{{ $t('form.no_availability') }}</span>
              </td>
            </tr>
          </tbody>
        </q-markup-table>
        <span v-else class="text-grey-6 italic">{{ $t('form.no_response') }}</span>
      </div>

      <!-- Unknown field type fallback -->
      <div v-else class="text-body2">
        <pre v-if="value" class="text-caption bg-grey-1 q-pa-sm">{{ JSON.stringify(value, null, 2) }}</pre>
        <span v-else class="text-grey-6 italic">{{ $t('form.no_response') }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';

const { t, locale } = useI18n();

const props = defineProps<{
  field: InputField | ChoiceField | GridField | TimetableField;
  value: any;
}>();

function isInputField(field: any): field is InputField {
  return ['text', 'textarea', 'number', 'date', 'email', 'tel', 'url'].includes(field.type);
}

function getTextValue(translation: Translation): string {
  if (typeof translation === 'string') return translation;
  return translation[locale.value as 'en' | 'nl'] || translation.nl;
}

function getOptionLabel(options: FieldOption[] | TranslatedFieldOption[], value: any): string {
  if (!options) return String(value);

  const option = options.find((opt) => opt.value === value);
  if (!option) return String(value);

  if ('label' in option && typeof option.label === 'object') {
    return getTextValue(option.label);
  }

  return String(option.label || value);
}

function formatInputValue(value: any, fieldType: string): string {
  if (value === null || value === undefined) return '';

  switch (fieldType) {
    case 'date':
      return new Date(value).toLocaleDateString(locale.value);
    case 'number':
      return Number(value).toLocaleString(locale.value);
    case 'tel':
      // Format phone numbers nicely if possible
      return String(value).replace(/(\d{3})(\d{3})(\d{4})/, '($1) $2-$3');
    default:
      return String(value);
  }
}
</script>

<style scoped>
.custom-form-field-viewer {
  border-left: 3px solid #e0e0e0;
  padding-left: 12px;
  margin-bottom: 16px;
}

.field-value-content {
  background-color: #f5f5f5;
  padding: 8px 12px;
  border-radius: 4px;
  display: inline-block;
  min-width: 120px;
}

.q-markup-table {
  border: 1px solid #e0e0e0;
}

.q-markup-table th {
  background-color: #f8f9fa;
  font-weight: 600;
}

.q-markup-table td {
  padding: 8px 12px;
}
</style>
