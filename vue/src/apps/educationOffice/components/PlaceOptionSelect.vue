<template>
  <q-select
    v-model="model"
    :clearable="asFilter || clearable"
    dense
    :rounded="asFilter"
    :outlined="asFilter"
    :options="options"
    :label="label"
    options-dense
    emit-value
    map-options
    :bg-color="asFilter && model !== null ? 'blue-1' : 'white'"
  >
    <template #selected-item="scope">
      <span class="ellipsis">{{ scope.opt.label }}</span>
    </template>
  </q-select>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';

const emit = defineEmits(['update:modelValue']);

const props = defineProps<{
  modelValue?: number | null;
  placeTypes: PlaceLocation[] | PlaceType[];
  label: string;
  asFilter?: boolean;
  clearable?: boolean;
}>();

const model = ref<number | null>(props.modelValue ?? null);

const options = computed(() =>
  props.placeTypes.map((placeType) => ({
    label: placeType.name,
    value: placeType.id,
  })),
);

watch(model, (val) => {
  emit('update:modelValue', val);
});

watch(
  () => props.modelValue,
  (val) => {
    model.value = val ?? null;
  },
  { immediate: true },
);
</script>
