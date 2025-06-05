<template>
  <q-input
    v-model="mutable"
    :label="label || $t('field.hour', 9)"
    :placeholder="placeholderText"
    :rules="validationRules"
    :error="hasError"
    :error-message="errorMessage"
    :class="inputClass"
    @update:model-value="handleInput"
    @blur="formatOnBlur"
  >
    <template v-slot:prepend>
      <q-icon :name="iconTime" />
    </template>
    <template v-slot:hint v-if="hint">
      {{ hint }}
    </template>
  </q-input>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import { iconTime } from '@/icons';

interface Emits {
  (e: 'update:modelValue', value: string): void;
}

const props = withDefaults(
  defineProps<{
    modelValue?: string;
    label?: string;
    icon?: string;
    hint?: string;
    maxHours?: number;
    minHours?: number;
    inputClass?: string;
    allowLargeHours?: boolean;
    required?: boolean;
  }>(),
  {
    modelValue: '',
    icon: 'schedule',
    maxHours: 999, // Changed to 999
    minHours: 0,
  },
);

const emit = defineEmits<Emits>();

const mutable = ref<string>(props.modelValue);
const hasError = ref<boolean>(false);
const errorMessage = ref<string>('');

const placeholderText = computed<string>(() => {
  return props.allowLargeHours ? 'e.g., 8, 8:30, 185:23' : 'e.g., 8, 8:30, 23:45';
});

// Helper function to parse and format input
const parseTimeInput = (input: string): string | null => {
  if (!input) return null;

  // Remove any whitespace
  input = input.trim();

  // If it's just a number (e.g., "8"), treat as hours
  if (/^\d+$/.test(input)) {
    const hours = parseInt(input);
    return `${hours}:00`;
  }

  // If it has colon, validate the format
  if (input.includes(':')) {
    const parts = input.split(':');
    if (parts.length === 2) {
      const hours = parseInt(parts[0]);
      const minutes = parseInt(parts[1]);

      if (!isNaN(hours) && !isNaN(minutes)) {
        // Pad minutes to 2 digits
        return `${hours}:${minutes.toString().padStart(2, '0')}`;
      }
    }
  }

  return null; // Invalid format
};

const validationRules = computed(() => {
  const rules = [];

  // Required validation
  if (props.required) {
    rules.push((val: string) => !!val || 'This field is required');
  }

  // Parse and validate format
  rules.push((val: string) => {
    if (!val) return true; // Allow empty if not required

    const parsed = parseTimeInput(val);
    if (!parsed) {
      return 'Enter hours (e.g., 8) or time (e.g., 8:30)';
    }

    const [hours, minutes] = parsed.split(':').map(Number);

    // Validate minutes
    if (minutes < 0 || minutes > 59) {
      return 'Minutes must be between 00 and 59';
    }

    // Validate hours range
    if (hours < props.minHours || hours > props.maxHours) {
      return `Hours must be between ${props.minHours} and ${props.maxHours}`;
    }

    // Validate 24-hour format if not allowing large hours
    if (!props.allowLargeHours && hours > 23) {
      return 'Hours must be between 0 and 23 for time format';
    }

    return true;
  });

  return rules;
});

const handleInput = (value: string | number | null) => {
  const stringValue = value?.toString() || '';
  mutable.value = stringValue;
  emit('update:modelValue', stringValue);

  // Reset error state when user types
  hasError.value = false;
  errorMessage.value = '';
};

const formatOnBlur = () => {
  const parsed = parseTimeInput(mutable.value);
  if (parsed) {
    mutable.value = parsed;
    emit('update:modelValue', parsed);
  } else if (!mutable.value || mutable.value.trim() === '') {
    // If field is empty, set to 0:00
    mutable.value = '0:00';
    emit('update:modelValue', '0:00');
  }
};

watch(
  () => props.modelValue,
  (newValue) => {
    mutable.value = newValue || '0:00';
  },
);
</script>
