<template>
  <div>
    <div v-for="(fieldset, idx) in formDefinition.fieldsets" :key="`fieldset-${idx}`">
      <div v-for="field in fieldset.fields" :key="field.code">
        <div v-if="field.type == 'composite' && ((formData[field.code] as []) || []).length">
          <h5 class="text-body1">{{ getTextValue(field.label) }}</h5>
          <q-markup-table flat dense class="ugent__data-table dense">
            <thead class="text-left">
              <tr>
                <th v-for="subfield in field.fields" :key="subfield.code">
                  {{ getTextValue(subfield.label) }}
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(obj, i) in formData[field.code]" :key="`entry-${i}`">
                <td v-for="subfield in field.fields" :key="subfield.code">
                  <span v-if="subfield.type == 'select'">{{
                    getOptionDisplay(obj[subfield.code], subfield.options)
                  }}</span>
                  <span v-else>{{ obj[subfield.code] ?? '' }}</span>
                </td>
              </tr>
            </tbody>
          </q-markup-table>
        </div>
        <div v-else-if="formData[field.code]">
          <h5 class="text-body1 q-mt-lg q-mb-sm">{{ getTextValue(field.label) }}</h5>
          <p>{{ formData[field.code] }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';

const props = defineProps<{
  formDefinition: CustomFormDefinition;
  formData: CustomFormData;
}>();

const { locale } = useI18n();

const lang = computed<'en' | 'nl'>(() => (locale.value === 'en' ? 'en' : 'nl'));

interface FieldOption {
  value: string | number | null;
  label: Translation;
}

function getTextValue(translation: Translation): string {
  if (typeof translation === 'string') return translation;
  return translation[locale.value as 'en' | 'nl'] || translation.nl;
}

function getOptionDisplay(option: string, options: FieldOption[]) {
  const optionsDict = options.reduce(
    (acc, cur) => {
      acc[cur.value as string] = getTextValue(cur.label);
      return acc;
    },
    {} as Record<string | number, string>,
  );

  return optionsDict[option] || option;
}
</script>
