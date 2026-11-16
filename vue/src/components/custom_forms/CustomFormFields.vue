<style scoped>
.ugent__data-table.dense td,
.ugent__data-table.dense th {
  padding: 4px 8px;
}
</style>

<template>
  <div v-if="!processing">
    <marked-div v-if="description" :text="description" class="q-mb-xl" />
    <div v-for="(fieldset, idx) in visibleFieldsets" :key="idx" class="q-mb-lg">
      <h5 v-if="fieldset.legend" class="text-body1 text-weight-regular q-mb-lg q-mt-none">
        {{ getTextValue(fieldset.legend) }}
      </h5>
      <div class="q-gutter-y-sm">
        <div v-for="field in fieldset.fields" :key="field.code" class="q-pb-md">
          <p class="text-body1">
            <q-badge v-if="field.required" color="orange" class="q-mt-xs q-ml-sm float-right">
              {{ $t('form.required') }}
            </q-badge>
            <span v-html="getTextValue(field.label)"></span>
          </p>

          <date-select
            v-if="isDateTimeField(field)"
            v-model="mutable[field.code] as string"
            :type="getDateTimeType(field)"
            :disable="disable"
            :options="getTimeValidationOptions(field as InputField)"
            dense
            filled
          >
            <template #append v-if="field.required">
              <q-icon :name="iconNotifyWarning" size="xs" color="orange" />
            </template>
          </date-select>

          <q-input
            v-else-if="isInputField(field)"
            v-model="mutable[field.code] as string"
            :type="getInputType(field.type)"
            :mask="(field as InputField).mask || undefined"
            :dense="(field as InputField).type !== 'textarea'"
            :disable="disable"
            filled
          >
            <template #label></template>
            <template #append v-if="field.required">
              <q-icon :name="iconNotifyWarning" size="xs" color="orange" />
            </template>
          </q-input>

          <q-select
            v-else-if="field.type === 'select'"
            v-model="mutable[field.code]"
            :options="field.options"
            :id="field.code"
            :name="field.code"
            :multiple="field.multiple"
            :disable="disable"
            emit-value
            map-options
            dense
            options-dense
          >
            <template #label></template>
          </q-select>

          <div v-else-if="field.type === 'option_group'">
            <q-option-group
              v-model="mutable[field.code]"
              :options="field.options as TranslatedFieldOption[]"
              :type="field.multiple ? 'checkbox' : 'radio'"
              :disable="disable"
              dense
            />
            <q-input
              v-if="
                field.other_option &&
                mutable[field.code] &&
                (mutable[field.code] as (number | string)[]).includes(field.other_option)
              "
              v-model="(mutable as any)[`${field.code}__${field.other_option}`]"
              :label="getOtherOptionLabel(field as ChoiceField)"
              type="text"
              filled
              dense
              class="q-ml-lg q-mt-sm"
              :disable="disable"
            />
          </div>

          <div v-else-if="field.type === 'option_grid'">
            <div v-for="row in field.rows" :key="String(row.value)" class="row text-body2 items-center">
              <div class="col-12 col-sm-6">{{ optionLabel(row) }}</div>
              <div v-for="col in field.options" :key="String(col.value)" class="col text-right">
                <q-checkbox
                  v-if="field.multiple"
                  v-model="mutable[field.code]"
                  :label="optionLabel(col)"
                  :val="`${row.value}_${col.value}`"
                  :disable="disable"
                  dense
                  class="q-mr-sm"
                />
                <q-radio
                  v-else
                  v-model="(mutable[field.code] as Record<string, string | number>)[String(row.value)]"
                  :label="optionLabel(col)"
                  :val="col.value"
                  :disable="disable"
                  dense
                  class="q-mr-sm"
                />
              </div>
              <div class="col-12 q-py-xs"><q-separator v-show="!$q.screen.lt.sm" /></div>
            </div>
          </div>

          <q-markup-table v-else-if="field.type === 'composite'" flat dense class="ugent__data-table dense">
            <thead class="text-left">
              <tr v-if="((mutable[field.code] as any[]) || []).length">
                <th v-for="f in field.fields" :key="f.code">
                  {{ getTextValue(f.label) }}
                </th>
                <th v-if="!disable"></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(_, rowIdx) in (mutable[field.code] as any[]) || []" :key="rowIdx">
                <td v-for="f in field.fields" :key="f.code">
                  <date-select
                    v-if="isDateTimeField(f)"
                    v-model="((mutable[field.code] as any) || [])[rowIdx][f.code]"
                    :type="getDateTimeType(f)"
                    :disable="disable"
                    :options="getCompositeTimeValidationOptions(f as InputField, field.code, Number(rowIdx))"
                    disable-popups
                    borderless
                  />
                  <q-input
                    v-else-if="isInputField(f)"
                    borderless
                    dense
                    v-model="((mutable[field.code] as any) || [])[rowIdx][f.code]"
                    :type="getInputType(f.type)"
                    :mask="(f as InputField).mask || undefined"
                    :disable="disable"
                    input-class="q-pa-none ellipsis"
                  />
                  <q-select
                    v-else-if="f.type === 'select'"
                    borderless
                    dense
                    v-model="((mutable[field.code] as any) || [])[rowIdx][f.code]"
                    :options="f.options"
                    :id="f.code"
                    :name="f.code"
                    :multiple="f.multiple"
                    :disable="disable"
                    emit-value
                    map-options
                    options-dense
                    class="ellipsis"
                  />
                </td>
                <td v-if="!disable">
                  <q-icon
                    @click="removeCompositeRow(field.code, Number(rowIdx))"
                    :name="iconDelete"
                    size="16px"
                    color="red"
                    class="cursor-pointer"
                  />
                </td>
              </tr>
            </tbody>
            <tfoot v-if="!disable">
              <q-btn @click="addCompositeRow(field)" outline color="grey-8" :label="$t('form.new')" class="q-mt-md" />
            </tfoot>
          </q-markup-table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { cloneDeep } from 'lodash-es';

import MarkedDiv from '../MarkedDiv.vue';
import DateSelect from '../forms/DateSelect.vue';

import { iconDelete, iconNotifyWarning } from '@/icons';
import {
  isInputField,
  isDateTimeField,
  getInputType,
  getTextValue as utilsGetTextValue,
  fieldsetIsVisible as utilsFieldsetIsVisible,
  initializeFieldValue,
  validateForm,
  getPendingFields,
  createTimeValidator,
} from '@/utils/formFields';

const { locale } = useI18n();

const props = withDefaults(
  defineProps<{
    definition: CustomFormDefinition;
    modelValue: CustomFormData;
    description?: string | null;
    disable?: boolean;
    lang?: string;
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

const processing = ref(false);
const mutable = ref<CustomFormData>(props.modelValue || {});

// Use provided lang or fall back to locale
const displayLang = computed(() => props.lang || locale.value);

// Translation helpers
function getTextValue(translation: Translation): string {
  return utilsGetTextValue(translation, displayLang.value);
}

// Label for the "other" free-text input of an option_group: prefer the explicit
// other_label, fall back to the matched option's label (string or Translation).
function getOtherOptionLabel(field: ChoiceField): string {
  if (field.other_label) return getTextValue(field.other_label);
  const option = field.options.find((o) => o.value === field.other_option);
  return option ? optionLabel(option) : '';
}

function optionLabel(option: FieldOption | TranslatedFieldOption): string {
  return typeof option.label === 'string' ? option.label : getTextValue(option.label);
}

// `as 'date' | 'time' | 'datetime'` cannot live in the template: the union `|`
// is parsed as a (deprecated) Vue 2 filter pipe by vue-eslint-parser.
function getDateTimeType(field: { type: string }): 'date' | 'time' | 'datetime' {
  return field.type as 'date' | 'time' | 'datetime';
}

// Time validation for regular fields
function getTimeValidationOptions(field: InputField) {
  if (field.validation && (field.type === 'time' || field.type === 'datetime')) {
    const compareFieldCode = field.validation.field;
    const validationType = field.validation.type;

    return (hr: number, min: number | null, _sec: number | null) => {
      const compareValue = mutable.value[compareFieldCode] as string;
      const validator = createTimeValidator(validationType, compareValue);
      return validator ? validator(hr, min) : true;
    };
  }
  return undefined;
}

// Time validation for composite fields
function getCompositeTimeValidationOptions(field: InputField, compositeFieldCode: string, rowIndex: number) {
  if (field.validation && (field.type === 'time' || field.type === 'datetime')) {
    const compareFieldCode = field.validation.field;
    const validationType = field.validation.type;

    return (hr: number, min: number | null, _sec: number | null) => {
      const compositeData = mutable.value[compositeFieldCode] as any[];
      if (!compositeData || !compositeData[rowIndex]) return true;

      const compareValue = compositeData[rowIndex][compareFieldCode] as string;
      const validator = createTimeValidator(validationType, compareValue);
      return validator ? validator(hr, min) : true;
    };
  }
  return undefined;
}

// Composite field operations
function addCompositeRow(field: CompositeField): void {
  const currentValue = mutable.value[field.code] as any[];
  mutable.value[field.code] = currentValue ? [...currentValue, {}] : [{}];
}

function removeCompositeRow(fieldCode: string, rowIndex: number): void {
  (mutable.value[fieldCode] as any[]).splice(rowIndex, 1);
}

// Fieldset visibility
function fieldsetIsVisible(fieldset: Fieldset): boolean {
  return utilsFieldsetIsVisible(fieldset, mutable.value);
}

// Translated form definition with options
const translatedFormDefinition = computed<CustomFormDefinition>(() => {
  const formDefinition = cloneDeep(props.definition);

  formDefinition.fieldsets.forEach((fieldset) => {
    fieldset.fields.forEach((field) => {
      if ((field.type === 'select' || field.type === 'option_group' || field.type === 'option_grid') && field.options) {
        field.options = (field.options as FieldOption[]).map((option) => ({
          ...option,
          label: displayLang.value === 'en' ? option.label.en : option.label.nl,
        })) as TranslatedFieldOption[];
      }
      if (field.type === 'composite' && (field as CompositeField).fields) {
        (field as CompositeField).fields.forEach((f: InputField | ChoiceField) => {
          if (['select'].includes(f.type) && (f as ChoiceField).options) {
            (f as ChoiceField).options = ((f as ChoiceField).options as FieldOption[]).map((option) => ({
              ...option,
              label: displayLang.value === 'en' ? option.label.en : option.label.nl,
            })) as TranslatedFieldOption[];
          }
        });
      }
      if (field.type === 'option_grid' && field.rows) {
        field.rows = (field.rows as FieldOption[]).map((row) => ({
          ...row,
          label: displayLang.value === 'en' ? row.label.en : row.label.nl,
        })) as TranslatedFieldOption[];
      }
    });
  });

  return formDefinition;
});

const visibleFieldsets = computed<Fieldset[]>(() => {
  return translatedFormDefinition.value.fieldsets.filter(
    (fieldset) => !processing.value && fieldsetIsVisible(fieldset),
  );
});

// Form validation
const pendingFields = computed<string[]>(() => {
  return getPendingFields(props.definition, mutable.value, displayLang.value);
});

const formIsValid = computed<boolean>(() => {
  return validateForm(props.definition, mutable.value);
});

// Initialize field values
function initializeFields(): void {
  processing.value = true;

  if (!mutable.value) {
    mutable.value = {};
  }

  props.definition.fieldsets.forEach((fieldset) => {
    if (!fieldsetIsVisible(fieldset)) {
      fieldset.fields.forEach((field) => {
        if (field.code in mutable.value) {
          delete mutable.value[field.code];
        }
      });
    } else {
      fieldset.fields.forEach((field) => {
        if (!(field.code in mutable.value)) {
          mutable.value[field.code] = initializeFieldValue(field);

          if ((field.type === 'select' || field.type === 'option_group') && field.multiple && field.other_option) {
            mutable.value[`${field.code}__${field.other_option}`] = '';
          }
        }
      });
    }
  });

  processing.value = false;
}

initializeFields();

// Watch for external modelValue changes
watch(
  () => props.modelValue,
  (value) => {
    mutable.value = value || {};
    initializeFields();
  },
);

// Watch for internal changes and emit
watch(
  mutable,
  (value) => {
    emit('update:modelValue', value);
    emit('update:isValid', formIsValid.value);
    emit('update:pendingFields', pendingFields.value);
  },
  { deep: true },
);

// Emit initial validation state
emit('update:isValid', formIsValid.value);
emit('update:pendingFields', pendingFields.value);
</script>
