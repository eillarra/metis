<template>
  <q-input
    :model-value="displayValue"
    @update:model-value="handleInput"
    dense
    :label="label"
    :placeholder="placeholder"
    :mask="mask"
    :error="hasValidationError"
    hide-bottom-space
    @blur="handleBlur"
  >
    <template v-slot:append v-if="!$attrs.readonly && !disablePopups">
      <template v-if="calendarType === 'date' || calendarType === 'datetime'">
        <q-icon :name="iconCalendarRange" size="xs" class="cursor-pointer">
          <q-popup-proxy cover transition-show="scale" transition-hide="scale">
            <q-date v-model="mutableDate" mask="YYYY-MM-DD" :options="dateOptions">
              <div class="row items-center justify-end">
                <q-btn v-close-popup :label="$t('form.close')" color="primary" flat />
              </div>
            </q-date>
          </q-popup-proxy>
        </q-icon>
      </template>
      <template v-if="calendarType === 'time' || calendarType === 'datetime'">
        <q-icon :name="iconTime" size="xs" class="cursor-pointer">
          <q-popup-proxy cover transition-show="scale" transition-hide="scale">
            <q-time v-model="mutableTime" format24h :options="timeOptions">
              <div class="row items-center justify-end">
                <q-btn v-close-popup :label="$t('form.close')" color="primary" flat />
              </div>
            </q-time>
          </q-popup-proxy>
        </q-icon>
      </template>
    </template>
  </q-input>
</template>

<script setup lang="ts">
import { computed, ref, watch, nextTick } from 'vue';
import { useI18n } from 'vue-i18n';

import { iconCalendarRange, iconTime } from '@/icons';

const { t } = useI18n();

const emit = defineEmits(['update:modelValue']);

const props = withDefaults(
  defineProps<{
    label?: string;
    type?: 'datetime' | 'date' | 'time' | undefined;
    modelValue: string | null | undefined;
    options?: (hr: number, min: number | null, sec: number | null) => boolean | null | undefined;
    minDate?: string | null | undefined;
    maxDate?: string | null | undefined;
    disablePopups?: boolean;
    roundMinutes?: number;
  }>(),
  {
    roundMinutes: 5,
  },
);

const calendarType = computed<'datetime' | 'date' | 'time'>(() => {
  if (props.type) return props.type;
  return 'date';
});

const roundMinutesValue = computed(() => props.roundMinutes);

const roundMinutesToNearest = (minutes: number, roundTo: number): number => {
  if (roundTo <= 1) return minutes; // No rounding for 1-minute precision or disabled
  return Math.ceil(minutes / roundTo) * roundTo;
};

const placeholder = computed(() => {
  if (calendarType.value === 'time') return 'HH:MM';
  if (calendarType.value === 'date') return 'YYYY-MM-DD';
  return 'YYYY-MM-DD HH:MM';
});

const mask = computed(() => {
  if (calendarType.value === 'time') return '##:##';
  if (calendarType.value === 'date') return '####-##-##';
  return '####-##-## ##:##';
});

const mutableDate = computed({
  get: () => {
    if (calendarType.value === 'time') return null;
    return props.modelValue ? props.modelValue.split('T')[0] : null;
  },
  set: (value: string | null) => {
    if (calendarType.value === 'time') return;

    if (calendarType.value === 'date') {
      emit('update:modelValue', value);
    } else if (calendarType.value === 'datetime') {
      emit(
        'update:modelValue',
        value && mutableTime.value ? `${value}T${mutableTime.value}` : value || mutableTime.value,
      );
    }
  },
});

const mutableTime = computed({
  get: () => {
    if (calendarType.value === 'date') return null;
    return props.modelValue
      ? calendarType.value === 'time'
        ? props.modelValue
        : props.modelValue.split('T')[1]
      : null;
  },
  set: (value: string | null) => {
    if (calendarType.value === 'date') return;

    if (calendarType.value === 'time') {
      emit('update:modelValue', value);
    } else if (calendarType.value === 'datetime') {
      emit(
        'update:modelValue',
        value && mutableDate.value ? `${mutableDate.value}T${value}` : mutableDate.value || value,
      );
    }
  },
});

// Date validation options
const dateOptions = computed(() => {
  if (!props.minDate && !props.maxDate) return undefined;

  return (date: string) => {
    if (props.minDate && date < props.minDate.split('T')[0]) return false;
    if (props.maxDate && date > props.maxDate.split('T')[0]) return false;
    return true;
  };
});

// Time validation options
const timeOptions = computed(() => {
  if (!props.options && !props.minDate && !props.maxDate && roundMinutesValue.value <= 1) return undefined;

  return (hr: number, min: number | null, sec: number | null) => {
    // Apply minute rounding for popup selection
    if (roundMinutesValue.value > 1 && min !== null) {
      const roundedMin = roundMinutesToNearest(min, roundMinutesValue.value);
      if (min !== roundedMin) return false;
    }

    // First apply custom options if provided
    if (props.options && !props.options(hr, min, sec)) return false;

    // Then apply datetime range validation only for datetime type
    if (calendarType.value === 'datetime' && mutableDate.value && (props.minDate || props.maxDate)) {
      const currentTime = `${hr.toString().padStart(2, '0')}:${(min || 0).toString().padStart(2, '0')}:${(sec || 0).toString().padStart(2, '0')}`;
      const currentDateTime = `${mutableDate.value}T${currentTime}`;

      if (props.minDate && currentDateTime < props.minDate) return false;
      if (props.maxDate && currentDateTime > props.maxDate) return false;
    }

    return true;
  };
});

const text = computed<string>(() => {
  if (!mutableDate.value && !mutableTime.value) return '';

  if (calendarType.value == 'time') {
    const timeValue = mutableTime.value ? mutableTime.value.substring(0, 5) : '';
    // Apply rounding to the display value if rounding is enabled
    if (timeValue && roundMinutesValue.value > 1) {
      const [hours, minutes] = timeValue.split(':');
      const minutesInt = parseInt(minutes, 10);
      const roundedMinutes = roundMinutesToNearest(minutesInt, roundMinutesValue.value);
      return `${hours}:${roundedMinutes.toString().padStart(2, '0')}`;
    }
    return timeValue;
  }

  if (calendarType.value == 'date') return mutableDate.value || '';

  const dateTime = `${mutableDate.value} ${mutableTime.value ? mutableTime.value.substring(0, 5) : ''}`;
  // Apply rounding to datetime display if rounding is enabled
  if (mutableTime.value && roundMinutesValue.value > 1) {
    const timePart = mutableTime.value.substring(0, 5);
    const [hours, minutes] = timePart.split(':');
    const minutesInt = parseInt(minutes, 10);
    const roundedMinutes = roundMinutesToNearest(minutesInt, roundMinutesValue.value);
    return `${mutableDate.value} ${hours}:${roundedMinutes.toString().padStart(2, '0')}`;
  }

  return dateTime;
});

// Use a ref to control the input display value - this ensures bulletproof display control
const displayValue = ref('');

// Watch the computed text and update display value immediately
watch(
  text,
  (newText) => {
    displayValue.value = newText;
  },
  { immediate: true },
);

// Handle all input changes with immediate rounding and display sync
const handleInput = (value: string | number | null) => {
  if (!value || typeof value !== 'string') {
    emit('update:modelValue', null);
    displayValue.value = '';
    return;
  }

  // Handle complete values with proper format and immediate rounding
  if (calendarType.value === 'time' && value.length === 5) {
    const [hours, minutes] = value.split(':');
    let minutesInt = parseInt(minutes, 10);

    // ALWAYS round minutes if rounding is enabled (> 1 minute precision)
    if (roundMinutesValue.value > 1) {
      minutesInt = roundMinutesToNearest(minutesInt, roundMinutesValue.value);
    }

    const timeValue = `${hours}:${minutesInt.toString().padStart(2, '0')}:00`;
    emit('update:modelValue', timeValue);

    // Force the display to show the rounded value immediately
    const roundedDisplay = `${hours}:${minutesInt.toString().padStart(2, '0')}`;
    nextTick(() => {
      displayValue.value = roundedDisplay;
    });
  } else if (calendarType.value === 'date' && value.length === 10) {
    emit('update:modelValue', value);
    displayValue.value = value;
  } else if (calendarType.value === 'datetime' && value.length === 16) {
    const [datePart, timePart] = value.split(' ');
    const [hours, minutes] = timePart.split(':');
    let minutesInt = parseInt(minutes, 10);

    // ALWAYS round minutes if rounding is enabled (> 1 minute precision)
    if (roundMinutesValue.value > 1) {
      minutesInt = roundMinutesToNearest(minutesInt, roundMinutesValue.value);
    }

    const timeValue = `${hours}:${minutesInt.toString().padStart(2, '0')}:00`;
    emit('update:modelValue', `${datePart}T${timeValue}`);

    // Force the display to show the rounded value immediately
    const roundedDisplay = `${datePart} ${hours}:${minutesInt.toString().padStart(2, '0')}`;
    nextTick(() => {
      displayValue.value = roundedDisplay;
    });
  } else {
    // For incomplete values, update display as user types but don't emit
    displayValue.value = value;
  }
};

// Validation state
const hasValidationError = computed(() => {
  if (!text.value) return false;

  if (calendarType.value === 'time' && text.value.length >= 5) {
    const [hoursStr, minutesStr] = text.value.split(':');
    const hours = parseInt(hoursStr, 10);
    let minutes = parseInt(minutesStr, 10);

    // Apply rounding for validation
    if (roundMinutesValue.value > 1) {
      minutes = roundMinutesToNearest(minutes, roundMinutesValue.value);
    }

    // Check if time options validation fails
    if (timeOptions.value && !timeOptions.value(hours, minutes, 0)) {
      return true;
    }
  }

  return false;
});

const handleBlur = () => {
  // Apply rounding when user finishes editing (blur event)
  const currentText = text.value;
  if (!currentText || roundMinutesValue.value <= 1) return;

  if (calendarType.value === 'time' && currentText.length === 5) {
    const [hours, minutes] = currentText.split(':');
    const minutesInt = parseInt(minutes, 10);
    const roundedMinutes = roundMinutesToNearest(minutesInt, roundMinutesValue.value);

    if (minutesInt !== roundedMinutes) {
      const timeValue = `${hours}:${roundedMinutes.toString().padStart(2, '0')}:00`;
      emit('update:modelValue', timeValue);
    }
  } else if (calendarType.value === 'datetime' && currentText.length === 16) {
    const [datePart, timePart] = currentText.split(' ');
    const [hours, minutes] = timePart.split(':');
    const minutesInt = parseInt(minutes, 10);
    const roundedMinutes = roundMinutesToNearest(minutesInt, roundMinutesValue.value);

    if (minutesInt !== roundedMinutes) {
      const timeValue = `${hours}:${roundedMinutes.toString().padStart(2, '0')}:00`;
      emit('update:modelValue', `${datePart}T${timeValue}`);
    }
  }
};
</script>
