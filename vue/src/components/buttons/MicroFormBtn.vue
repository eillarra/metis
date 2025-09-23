<template>
  <q-icon
    @click="handleClick"
    :name="loading || internalLoading ? iconHourglass : icon"
    :color="loading || internalLoading ? 'grey-5' : color"
    :size="size"
    :class="loading || internalLoading ? 'cursor-not-allowed' : 'cursor-pointer'"
  />
</template>

<script setup lang="ts">
import { ref } from 'vue';

import { iconHourglass } from '@/icons';

interface Props {
  loading?: boolean;
  disabled?: boolean;
  icon: string;
  color?: string;
  size?: string;
}

const props = withDefaults(defineProps<Props>(), {
  loading: false,
  disabled: false,
  color: 'ugent',
  size: 'xs',
});

const emit = defineEmits<{
  click: [];
}>();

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
