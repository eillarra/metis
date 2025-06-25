<template>
  <q-input :model-value="currentValue" @update:model-value="updateValue" :type="type" :label="label" dense>
    <template #append>
      <div class="use-default-q-btn q-gutter-xs q-pl-md">
        <q-btn
          :color="activeLang === 'nl' ? 'primary' : 'grey-3'"
          :text-color="activeLang === 'nl' ? 'white' : 'grey-7'"
          @click="$emit('update:activeLang', 'nl')"
          label="NL"
          size="sm"
          round
          dense
          no-caps
          unelevated
        />
        <q-btn
          :color="activeLang === 'en' ? 'primary' : 'grey-3'"
          :text-color="activeLang === 'en' ? 'white' : 'grey-7'"
          @click="$emit('update:activeLang', 'en')"
          label="EN"
          size="sm"
          round
          dense
          no-caps
          unelevated
        />
      </div>
    </template>
  </q-input>
</template>

<script setup lang="ts">
import { computed } from 'vue';

interface TranslatedValue {
  nl?: string;
  en?: string;
}

const props = withDefaults(
  defineProps<{
    modelValue: TranslatedValue | null | undefined;
    activeLang: string;
    label?: string;
    type?:
      | 'text'
      | 'textarea'
      | 'email'
      | 'tel'
      | 'number'
      | 'password'
      | 'search'
      | 'url'
      | 'time'
      | 'date'
      | 'datetime-local'
      | 'file';
  }>(),
  {
    modelValue: () => ({}),
    type: 'text',
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: TranslatedValue];
  'update:activeLang': [lang: string];
}>();

const currentValue = computed(() => {
  return props.modelValue?.[props.activeLang as keyof TranslatedValue] || '';
});

function updateValue(value: string | number | null) {
  const stringValue = value?.toString() || '';
  const updatedValue = { ...props.modelValue };
  updatedValue[props.activeLang as keyof TranslatedValue] = stringValue;
  emit('update:modelValue', updatedValue);
}
</script>
