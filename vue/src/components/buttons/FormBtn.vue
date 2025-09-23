<template>
  <q-btn
    :loading="loading || internalLoading"
    :disabled="disabled || loading || internalLoading"
    @click="handleClick"
    v-bind="$attrs"
  />
</template>

<script setup lang="ts">
import { ref } from 'vue';

interface Props {
  loading?: boolean;
  disabled?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  loading: false,
  disabled: false,
});

const emit = defineEmits<{
  click: [];
}>();

defineOptions({
  inheritAttrs: false,
});

const internalLoading = ref(false);

function handleClick() {
  if (props.loading || props.disabled || internalLoading.value) return;

  // Set internal loading immediately to prevent race condition
  internalLoading.value = true;

  emit('click');

  // Reset internal loading after a short delay to allow parent to set its loading state
  setTimeout(() => {
    internalLoading.value = false;
  }, 100);
}
</script>
