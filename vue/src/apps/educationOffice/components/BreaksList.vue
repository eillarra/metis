<template>
  <div>
    <h6 class="col-12 col-md-3 q-mt-xl q-mb-md">{{ $t('break', 9) }}</h6>
    <div v-for="(breakObj, index) in mutable" :key="index" class="row q-mb-sm q-col-gutter-md items-center">
      <div class="col">
        <date-select
          v-model="breakObj.start_date"
          :label="$t('field.start_date')"
          :min="internshipStartDate"
          :max="breakObj.end_date || internshipEndDate"
          required
          dense
          outlined
        />
      </div>
      <div class="col">
        <date-select
          v-model="breakObj.end_date"
          :label="$t('field.end_date')"
          :min="breakObj.start_date || internshipStartDate"
          :max="internshipEndDate"
          required
          dense
          outlined
        />
      </div>
      <div class="col-auto use-default-q-btn">
        <q-btn :icon="iconDelete" flat round color="negative" size="sm" @click="removeBreak(index)" />
      </div>
    </div>
    <div class="row q-mt-md">
      <div class="col">
        <q-btn :icon="iconAdd" :label="$t('form.add')" flat color="primary" @click="addBreak" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue';
import { cloneDeep } from 'lodash-es';

import DateSelect from '@/components/forms/DateSelect.vue';

import { iconAdd, iconDelete } from '@/icons';

const emit = defineEmits(['update:modelValue']);

const props = defineProps<{
  modelValue: InternshipBreak[];
  internshipStartDate: string;
  internshipEndDate: string;
}>();

const mutable = ref<InternshipBreak[]>([]);

const addBreak = () => {
  mutable.value.push({ start_date: '', end_date: '' });
  nextTick(() => {
    // Potentially focus the new input or scroll into view
  });
};

const removeBreak = (index: number) => {
  mutable.value.splice(index, 1);
};

watch(
  () => props.modelValue,
  (val) => {
    mutable.value = cloneDeep(val);
  },
  { immediate: true, deep: true },
);

watch(
  mutable,
  (val) => {
    const validBreaks = val.filter(
      (b: InternshipBreak) =>
        b.start_date &&
        b.end_date &&
        b.start_date > props.internshipStartDate &&
        b.end_date < props.internshipEndDate &&
        b.start_date <= b.end_date,
    );

    validBreaks.sort((a: InternshipBreak, b: InternshipBreak) => (a.start_date > b.start_date ? 1 : -1));

    if (JSON.stringify(validBreaks) !== JSON.stringify(props.modelValue)) {
      emit('update:modelValue', val);
    }
  },
  { deep: true },
);
</script>
